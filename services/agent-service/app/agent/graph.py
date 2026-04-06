import logging

from langchain_openrouter import ChatOpenRouter
from langgraph.prebuilt import create_react_agent

logger = logging.getLogger(__name__)


def create_sales_assistant_agent(
    llm: ChatOpenRouter,
    tools: list,
    system_prompt: str,
    *,
    checkpointer=None,
):
    """
    Создаёт LangGraph ReAct-агента.

    :param llm: LLM-модель (ChatOpenAI с OpenRouter base_url)
    :param tools: Список инструментов агента
    :param system_prompt: Системный промпт, определяющий поведение агента
    :returns: Скомпилированный LangGraph граф
    """
    agent = create_react_agent(
        model=llm,
        tools=tools,
        prompt=system_prompt,
        checkpointer=checkpointer,
    )
    logger.info(f"Agent created with {len(tools)} tools: " f"{[t.name for t in tools]}")
    return agent
