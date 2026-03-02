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
    async def rag_search(
        query: Annotated[str, "Поисковый запрос на русском языке. Переформулируй если запрос пользователя размытый."],
        sources: Annotated[
            Optional[list[str]],
            (
                "Необязательный список slug-ов статей для сужения поиска по конкретным источникам. "
                "Используй значения поля 'source' из результатов предыдущего вызова rag_search. "
                "Например: ['step-one-fbs-order-processing', 'step-two-fbs-order-processing']. "
                "Оставь None для поиска по всей базе знаний."
            ),
        ] = None,
    ) -> str:
        """Поиск по базе знаний Wildberries для продавцов (104 статьи на русском языке).

        ОБЯЗАТЕЛЬНО используй, если вопрос касается:

        1. ЗАКАЗЫ И ВЫПОЛНЕНИЕ: FBS/FBW/DBS-модели продаж, обработка заказов (5 этапов),
           сроки и штрафы, упаковка и маркировка, пропуск на склад, отправка в пункты выдачи,
           отслеживание доставки, возвраты, рейтинг логиста.

        2. ЦЕНЫ И ФИНАНСЫ: комиссии по категориям, ценообразование и скидки, индекс цен,
           ценовой карантин, расчёт компенсации продавцу, тарифы на хранение и логистику,
           погашение задолженности, коэффициент вознаграждения.

        3. ТОВАРЫ И КОНТЕНТ: создание и редактирование карточек товара, требования к фото
           (товарная/модельная/детальная съёмка), штрихкоды (GTIN), rich-контент, A/B-тест фото,
           слияние карточек, спецкатегории (ювелирка, книги, БАДы, товары для взрослых, косметика).

        4. ДОГОВОР И СООТВЕТСТВИЕ: оферта (22 раздела), запрещённые товары, обязательные документы
           (УПД, ГИСС ДМДК), маркировка и таможня, продажи в Беларусь и страны ТС.

        5. ОТЗЫВЫ И АНАЛИТИКА: система отзывов, баллы за отзывы, рейтинг доставки,
           аналитика на портале продавца, еженедельные отчёты о продажах.

        6. ПРОЧЕЕ: цифровые товары, защита от мошенничества, портал продавца.

        Правила вызова:
        - Вызывай НЕСКОЛЬКО РАЗ если вопрос многоаспектный или первый результат неполный.
        - Переформулируй размытый запрос перед поиском.
        - Параметр sources: используй значения поля 'source' из предыдущих результатов,
          чтобы углубиться по конкретным статьям во втором вызове.
        - НЕ используй для приветствий, общих вопросов не о Wildberries, простых вычислений."""
        try:
            logger.info(f"RAG search: query='{query[:80]}...'")

            qdrant_filter = {"source": sources} if sources else None

            documents_with_scores = await retriever.retrieve(
                query,
                top_k=fetch_k,
                score_threshold=score_threshold,
                filter=qdrant_filter,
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
