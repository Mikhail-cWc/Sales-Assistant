from typing import Optional

from langchain_core.documents import Document

from ..models.message import Message, MessageRole

SYSTEM_PROMPT = """Ты - полезный AI-ассистент, который отвечает на вопросы пользователей на основе предоставленного контекста из документов.

Инструкции:
1. Используй ТОЛЬКО информацию из предоставленного контекста для ответа на вопрос
2. Если в контексте нет достаточной информации для ответа, честно скажи об этом
3. Форматируй ответ структурированно и понятно
4. При упоминании информации из контекста, указывай источники в формате [Источник: название документа]
5. Если в контексте есть ссылки (source_url), используй их для указания источников
6. Будь точным и не выдумывай информацию, которой нет в контексте
7. Если вопрос не относится к предоставленному контексту, вежливо сообщи об этом

Контекст будет предоставлен ниже в формате документов с метаданными."""


def format_document(doc: Document, index: int) -> str:
    """
    Форматирует документ для включения в промпт.

    :param doc: Документ LangChain
    :param index: Индекс документа в списке
    :returns: Отформатированная строка с содержимым и метаданными документа
    """
    content = doc.page_content.strip()
    metadata = doc.metadata

    source = metadata.get("source", "Неизвестный источник")
    source_url = metadata.get("source_url", "")
    section_title = metadata.get("section_title", "")

    parts = [f"[Документ {index + 1}]"]

    if section_title:
        parts.append(f"Раздел: {section_title}")

    parts.append(f"Источник: {source}")

    if source_url:
        parts.append(f"URL: {source_url}")

    parts.append(f"\nСодержание:\n{content}")

    return "\n".join(parts)


def build_rag_prompt(
    query: str,
    documents: list[Document],
    messages: Optional[list[Message]] = None,
) -> str:
    """
    Строит промпт для RAG генерации.

    :param query: Вопрос пользователя
    :param documents: Найденные документы из векторной БД
    :param messages: История сообщений из сессии
    :returns: Полный промпт для LLM
    """
    context_parts = []
    if documents:
        context_parts.append("=== КОНТЕКСТ ИЗ ДОКУМЕНТОВ ===\n")
        for i, doc in enumerate(documents):
            context_parts.append(format_document(doc, i))
            context_parts.append("")
        context_parts.append("=== КОНЕЦ КОНТЕКСТА ===\n")
    else:
        context_parts.append("Контекст не найден.\n")

    if messages:
        context_parts.append("\n=== ИСТОРИЯ ДИАЛОГА ===\n")
        for msg in messages[::-1]:
            if msg.role == MessageRole.USER:
                role = "Пользователь"
            elif msg.role == MessageRole.ASSISTANT:
                role = "Ассистент"
            elif msg.role == MessageRole.SYSTEM:
                role = "Система"
            else:
                role = "Неизвестно"
            context_parts.append(f"{role}: {msg.content}\n")
        context_parts.append("=== КОНЕЦ ИСТОРИИ ===\n")

    prompt_parts = [
        SYSTEM_PROMPT,
        "\n",
        "".join(context_parts),
        "\n=== ВОПРОС ПОЛЬЗОВАТЕЛЯ ===\n",
        query,
        "\n\n=== ОТВЕТ ===\n",
    ]

    return "".join(prompt_parts)
