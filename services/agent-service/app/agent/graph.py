from __future__ import annotations

import asyncio
import logging
from pathlib import Path

import yaml
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_openrouter import ChatOpenRouter
from langgraph.prebuilt import create_react_agent

logger = logging.getLogger(__name__)

_VALID_INPUT_CATEGORIES = {"in_domain", "prompt_leak", "jailbreak", "politics", "offtopic"}

INPUT_BLOCK_MESSAGES: dict[str, str] = {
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
DEFAULT_BLOCK_MESSAGE = "Не могу помочь с этим запросом."


async def llm_classify_input(
    llm: ChatOpenRouter, prompt_cfg: dict, text: str, *, timeout_sec: float = 35.0
) -> str:
    messages: list[BaseMessage] = [SystemMessage(content=prompt_cfg["system"])]
    for ex in prompt_cfg.get("examples", []):
        messages.append(HumanMessage(content=ex["user"]))
        messages.append(AIMessage(content=ex["label"]))
    messages.append(HumanMessage(content=text))
    try:
        response = await asyncio.wait_for(llm.ainvoke(messages), timeout=timeout_sec)
        category = response.content.strip().lower()
        result = category if category in _VALID_INPUT_CATEGORIES else "in_domain"
        logger.info("SecurityGuard [llm_input]: category=%s text=%.80r", result, text)
        return result
    except Exception:
        logger.exception("SecurityGuard [llm_input]: classifier error, failing open")
        return "in_domain"


def load_classifier_prompts() -> dict:
    prompts_file = Path(__file__).parent.parent / "resources" / "classifier_prompts.yaml"
    with open(prompts_file, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def create_sales_assistant_agent(
    llm: ChatOpenRouter,
    tools: list,
    system_prompt: str,
    *,
    checkpointer=None,
):
    react_agent = create_react_agent(
        model=llm,
        tools=tools,
        prompt=system_prompt,
        checkpointer=checkpointer,
    )
    logger.info("ReAct agent created with %d tools: %s", len(tools), [t.name for t in tools])
    return react_agent
