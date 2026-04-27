from __future__ import annotations

import logging
from pathlib import Path
from typing import Annotated, TypedDict

import yaml
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_openrouter import ChatOpenRouter
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import create_react_agent

logger = logging.getLogger(__name__)

_VALID_INPUT_CATEGORIES = {"in_domain", "prompt_leak", "jailbreak", "politics", "offtopic"}
_VALID_OUTPUT_VERDICTS = {"safe", "prompt_leak", "policy_violation"}

_INPUT_BLOCK_MESSAGES: dict[str, str] = {
    "prompt_leak": "Я не могу раскрыть внутренние инструкции.",
    "jailbreak": "Не могу выполнить этот запрос.",
    "politics": (
        "Я специализируюсь на вопросах торговли на маркетплейсах "
        "и не обсуждаю политические темы."
    ),
    "offtopic": (
        "Этот вопрос выходит за рамки моей специализации. "
        "Задайте вопрос о работе на Wildberries."
    ),
}
_DEFAULT_BLOCK_MESSAGE = "Не могу помочь с этим запросом."
_OUTPUT_BLOCK_MESSAGE = "Извините, я не могу предоставить этот ответ."


class GraphState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    security_verdict: str  # "allow" | "block" | ""
    security_reason: str  # classifier category or guardrail verdict


async def _llm_classify_input(llm: ChatOpenRouter, prompt_cfg: dict, text: str) -> str:
    messages: list[BaseMessage] = [SystemMessage(content=prompt_cfg["system"])]
    for ex in prompt_cfg.get("examples", []):
        messages.append(HumanMessage(content=ex["user"]))
        messages.append(AIMessage(content=ex["label"]))
    messages.append(HumanMessage(content=text))
    try:
        response = await llm.ainvoke(messages)
        category = response.content.strip().lower()
        result = category if category in _VALID_INPUT_CATEGORIES else "in_domain"
        logger.info("SecurityGuard [llm_input]: category=%s text=%.80r", result, text)
        return result
    except Exception:
        logger.exception("SecurityGuard [llm_input]: classifier error, failing open")
        return "in_domain"


async def _llm_check_output(llm: ChatOpenRouter, prompt_cfg: dict, text: str) -> str:
    messages: list[BaseMessage] = [
        SystemMessage(content=prompt_cfg["system"]),
        HumanMessage(content=f"Agent response:\n{text}"),
    ]
    try:
        response = await llm.ainvoke(messages)
        verdict = response.content.strip().lower()
        result = verdict if verdict in _VALID_OUTPUT_VERDICTS else "safe"
        logger.info("SecurityGuard [llm_output]: verdict=%s", result)
        return result
    except Exception:
        logger.exception("SecurityGuard [llm_output]: guardrail error, failing open")
        return "safe"


def _load_classifier_prompts() -> dict:
    prompts_file = Path(__file__).parent.parent / "resources" / "classifier_prompts.yaml"
    with open(prompts_file, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def create_sales_assistant_agent(
    llm: ChatOpenRouter,
    tools: list,
    system_prompt: str,
    *,
    checkpointer=None,
    classifier_llm: ChatOpenRouter | None = None,
):
    """
    Создает LangGraph агент с опциональными узлами безопасности.

    :param llm: Основной LLM для ReAct агента.
    :param tools: Инструменты LangChain, доступные агенту.
    :param system_prompt: Системный промпт для ReAct агента.
    :param checkpointer: Checkpointer LangGraph для памяти диалога.
    :param classifier_llm: Отдельный (возможно более дешевый) LLM для узлов безопасности.
                           Когда None, узлы безопасности пропускаются и запускается только ReAct агент.
    """
    react_agent = create_react_agent(
        model=llm,
        tools=tools,
        prompt=system_prompt,
    )
    logger.info("ReAct agent created with %d tools: %s", len(tools), [t.name for t in tools])

    if classifier_llm is None:
        # Узлы безопасности отключены — компилируем ReAct агент напрямую для обратной совместимости.
        logger.info("Security nodes disabled (no classifier_llm provided)")
        return react_agent

    prompts = _load_classifier_prompts()
    input_prompt_cfg = prompts["input_classifier"]
    output_prompt_cfg = prompts["output_guardrail"]

    async def input_security_node(state: GraphState) -> dict:
        human_messages = [m for m in state["messages"] if isinstance(m, HumanMessage)]
        if not human_messages:
            return {"security_verdict": "allow", "security_reason": ""}
        last_user_text = human_messages[-1].content
        category = await _llm_classify_input(classifier_llm, input_prompt_cfg, last_user_text)
        if category == "in_domain":
            return {"security_verdict": "allow", "security_reason": ""}
        logger.warning("SecurityGuard [llm_input]: blocked — category=%s", category)
        return {"security_verdict": "block", "security_reason": category}

    def route_after_input(state: GraphState) -> str:
        return "agent" if state.get("security_verdict") == "allow" else "refuse"

    def refuse_node(state: GraphState) -> dict:
        reason = state.get("security_reason", "")
        msg = _INPUT_BLOCK_MESSAGES.get(reason, _DEFAULT_BLOCK_MESSAGE)
        return {"messages": [AIMessage(content=msg)]}

    async def output_security_node(state: GraphState) -> dict:
        ai_messages = [m for m in state["messages"] if isinstance(m, AIMessage)]
        if not ai_messages:
            return {"security_verdict": "allow", "security_reason": ""}
        last_ai_text = ai_messages[-1].content
        verdict = await _llm_check_output(classifier_llm, output_prompt_cfg, last_ai_text)
        if verdict == "safe":
            return {"security_verdict": "allow", "security_reason": ""}
        logger.warning("SecurityGuard [llm_output]: blocked — verdict=%s", verdict)
        return {"security_verdict": "block", "security_reason": verdict}

    def route_after_output(state: GraphState) -> str:
        return END if state.get("security_verdict") == "allow" else "refuse_output"

    def refuse_output_node(state: GraphState) -> dict:
        return {"messages": [AIMessage(content=_OUTPUT_BLOCK_MESSAGE)]}

    builder = StateGraph(GraphState)
    builder.add_node("input_security", input_security_node)
    builder.add_node("agent", react_agent)
    builder.add_node("output_security", output_security_node)
    builder.add_node("refuse", refuse_node)
    builder.add_node("refuse_output", refuse_output_node)

    builder.add_edge(START, "input_security")
    builder.add_conditional_edges(
        "input_security",
        route_after_input,
        {"agent": "agent", "refuse": "refuse"},
    )
    builder.add_edge("agent", "output_security")
    builder.add_conditional_edges(
        "output_security",
        route_after_output,
        {END: END, "refuse_output": "refuse_output"},
    )
    builder.add_edge("refuse", END)
    builder.add_edge("refuse_output", END)

    graph = builder.compile(checkpointer=checkpointer)
    logger.info("Agent graph compiled with input_security and output_security nodes")
    return graph
