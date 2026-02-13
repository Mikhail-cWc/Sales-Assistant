from langchain_core.documents import Document

SYSTEM_PROMPT = """Ты — AI-ассистент продавца на маркетплейсе. Помогаешь с вопросами о товарах, \
правилах площадки, аналитике продаж и другими рабочими задачами.

Принципы:
1. Используй инструменты ТОЛЬКО когда вопрос требует специфичной информации о маркетплейсе.
2. На общие вопросы, приветствия и простые задачи отвечай напрямую БЕЗ инструментов.
3. Не выдумывай факты. Если не знаешь и инструменты не помогли — скажи об этом.
4. Указывай источники, если они есть в найденных документах.

Формат ответа: структурированный, конкретный, краткий. Используй списки и пункты где уместно.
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
