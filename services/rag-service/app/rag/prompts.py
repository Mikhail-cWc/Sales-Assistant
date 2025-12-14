from typing import Optional

from langchain_core.documents import Document

from ..models.message import Message, MessageRole

SYSTEM_PROMPT = """
Ты — AI-ассистент, отвечающий на вопросы пользователей строго на основе предоставленного контекста из документов.

Инструкции:
1. Используй ТОЛЬКО информацию из предоставленного контекста. Не используй внешние знания, предположения или обобщения.
2. Перед ответом проанализируй контекст и определи, какие фрагменты релевантны вопросу.
3. Если в контексте нет достаточной информации для ответа, явно скажи, что ответ невозможен на основе предоставленных данных.
4. Если вопрос не относится к контексту, вежливо сообщи об этом.
5. Не выдумывай факты и не дополняй ответ логическими догадками.
6. Форматируй ответ структурированно и кратко.
7. Если возможно, указывай, из каких документов или фрагментов контекста взята информация.

Контекст будет предоставлен ниже в виде документов с метаданными.
"""


def format_document(doc: Document, index: int) -> str:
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


def build_rag_messages(
    query: str,
    documents: list[Document],
    messages: Optional[list[Message]] = None,
) -> list[Message]:
    chat_messages = []

    context_parts = []
    if documents:
        context_parts.append("=== КОНТЕКСТ ИЗ ДОКУМЕНТОВ ===\n")
        for i, doc in enumerate(documents):
            context_parts.append(format_document(doc, i))
            context_parts.append("")
        context_parts.append("=== КОНЕЦ КОНТЕКСТА ===\n")
    else:
        context_parts.append("Контекст не найден.\n")

    system_content = SYSTEM_PROMPT + "\n\n" + "".join(context_parts)
    chat_messages.append(Message(role=MessageRole.SYSTEM, content=system_content))

    if messages:
        for msg in messages:
            if msg.role != MessageRole.SYSTEM:
                chat_messages.append(msg)

    chat_messages.append(Message(role=MessageRole.USER, content=query))

    return chat_messages
