import json
import logging
from typing import Annotated, Optional

from langchain_core.tools import tool

from ...rag.grader import grade_documents_by_score
from ...rag.retriever import DocumentRetriever

logger = logging.getLogger(__name__)


def create_rag_search_tool(
    retriever: DocumentRetriever,
    default_top_k: int = 5,
    score_threshold: float = 0.7,
    relative_threshold: Optional[float] = 0.8,
    score_drop_threshold: Optional[float] = 0.15,
):
    fetch_k = default_top_k * 3

    @tool
    async def rag_search(
        query: Annotated[
            str,
            "Поисковый запрос на русском языке. Переформулируй если запрос пользователя размытый.",
        ],
        sources: Annotated[
            Optional[list[str]],
            (
                "Необязательный список slug-ов статей для сужения поиска по конкретным источникам. "
                "Используй значения поля 'source' из документов предыдущего вызова rag_search. "
                "Например: ['step-one-fbs-order-processing', 'step-two-fbs-order-processing']. "
                "Оставь None для поиска по всей базе знаний."
            ),
        ] = None,
    ) -> str:
        """Поиск по базе знаний Wildberries для продавцов (104 статьи на русском языке).
        Возвращает JSON: {"status": "ok"|"not_found"|"error", "count": N, "documents": [...], "summary": "..."}.
        Каждый документ содержит поля: index, source (slug для повторного поиска), section_title, content.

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
        - Параметр sources: используй значения поля 'source' из документов предыдущего ответа,
          чтобы углубиться по конкретным статьям во втором вызове.
        - НЕ используй для приветствий, общих вопросов не о Wildberries, простых вычислений."""
        try:
            logger.info("RAG search: query='%s'", query[:80])

            qdrant_filter = {"source": sources} if sources else None

            documents_with_scores = await retriever.retrieve(
                query,
                top_k=fetch_k,
                score_threshold=score_threshold,
                filter=qdrant_filter,
            )

            if not documents_with_scores:
                return json.dumps(
                    {
                        "status": "not_found",
                        "count": 0,
                        "documents": [],
                        "summary": "По запросу не найдено релевантных документов.",
                    },
                    ensure_ascii=False,
                )

            scores = [s for _, s in documents_with_scores]
            logger.info(
                "Retrieved %d docs. Scores: min=%.3f, max=%.3f, avg=%.3f",
                len(documents_with_scores),
                min(scores),
                max(scores),
                sum(scores) / len(scores),
            )

            documents_with_scores = grade_documents_by_score(
                documents_with_scores,
                min_score=score_threshold,
                relative_threshold=relative_threshold,
                score_drop_threshold=score_drop_threshold,
            )

            if not documents_with_scores:
                return json.dumps(
                    {
                        "status": "not_found",
                        "count": 0,
                        "documents": [],
                        "summary": "Найденные документы имеют слишком низкий score релевантности.",
                    },
                    ensure_ascii=False,
                )

            top_docs = documents_with_scores[:default_top_k]
            result_docs = []
            for i, (doc, score) in enumerate(top_docs):
                metadata = doc.metadata
                result_docs.append(
                    {
                        "index": i + 1,
                        "source": metadata.get("source", ""),
                        "section_title": metadata.get("section_title", ""),
                        "content": doc.page_content.strip(),
                    }
                )
                logger.debug("Doc %d: score=%.3f", i, score)

            logger.info("Returning %d documents", len(top_docs))
            return json.dumps(
                {
                    "status": "ok",
                    "count": len(result_docs),
                    "documents": result_docs,
                    "summary": f"Найдено {len(result_docs)} документа(-ов) по запросу.",
                },
                ensure_ascii=False,
            )

        except Exception as exc:
            logger.error("Error in rag_search: %s", exc, exc_info=True)
            return json.dumps(
                {
                    "status": "error",
                    "count": 0,
                    "documents": [],
                    "summary": f"Ошибка при поиске документов: {exc}",
                },
                ensure_ascii=False,
            )

    return rag_search
