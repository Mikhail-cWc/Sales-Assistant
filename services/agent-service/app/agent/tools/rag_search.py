import logging
from typing import Annotated, Optional

from langchain_core.tools import tool

from ...rag.grader import grade_documents_by_score
from ...rag.prompts import format_document
from ...rag.retriever import DocumentRetriever

logger = logging.getLogger(__name__)


def create_rag_search_tool(
    retriever: DocumentRetriever,
    default_top_k: int = 5,
    score_threshold: float = 0.7,
    relative_threshold: Optional[float] = 0.8,
    score_drop_threshold: Optional[float] = 0.15,
):
    """
    Фабричная функция для создания RAG search tool.

    :param retriever: DocumentRetriever для поиска в векторной БД
    :param default_top_k: Количество документов в финальном результате
    :param score_threshold: Минимальный порог similarity score
    :param relative_threshold: Мин. отношение score к лучшему (None — отключить)
    :param score_drop_threshold: Макс. допустимое падение score (None — отключить)
    """
    fetch_k = default_top_k * 3

    @tool
    async def rag_search(query: Annotated[str, "Поисковый запрос на естественном языке"]) -> str:
        """Поиск по базе знаний маркетплейса.

        Используй когда:
        - Нужна информация о правилах площадки, комиссиях, требованиях
        - Продавец спрашивает про инструкции по работе с маркетплейсом
        - Требуется актуальная документация или регламенты

        НЕ используй если вопрос общий и не требует специфичной информации."""
        try:
            logger.info(f"RAG search: query='{query[:80]}...'")

            documents_with_scores = await retriever.retrieve(
                query,
                top_k=fetch_k,
                score_threshold=score_threshold,
            )

            if not documents_with_scores:
                return "По запросу не найдено релевантных документов."

            scores = [s for _, s in documents_with_scores]
            logger.info(
                f"Retrieved {len(documents_with_scores)} docs. "
                f"Scores: min={min(scores):.3f}, max={max(scores):.3f}, "
                f"avg={sum(scores) / len(scores):.3f}"
            )

            documents_with_scores = grade_documents_by_score(
                documents_with_scores,
                min_score=score_threshold,
                relative_threshold=relative_threshold,
                score_drop_threshold=score_drop_threshold,
            )

            if not documents_with_scores:
                return "Найденные документы имеют слишком низкий score релевантности."

            top_docs = documents_with_scores[:default_top_k]

            parts = []
            for i, (doc, score) in enumerate(top_docs):
                parts.append(format_document(doc, i))
                logger.debug(f"Doc {i}: score={score:.3f}")

            logger.info(f"Returning {len(top_docs)} documents")
            return "\n\n".join(parts)

        except Exception as e:
            logger.error(f"Error in rag_search: {e}", exc_info=True)
            return f"Ошибка при поиске документов: {str(e)}"

    return rag_search
