import logging
from typing import Optional

from langchain_core.documents import Document

from ..tracing.dummy_tracer import DummyTrace
from ..tracing.tracer import Tracer
from ..vectore_store.base import VectorStoreManager

logger = logging.getLogger(__name__)


class DocumentRetriever:
    """
    Класс для поиска релевантных документов в векторной базе данных.

    Инкапсулирует логику поиска документов, включая трассировку,
    извлечение метаданных и фильтрацию результатов.
    """

    def __init__(
        self,
        vector_store: VectorStoreManager,
        default_top_k: int = 5,
        tracer: Optional[Tracer] = None,
    ):
        """
        Инициализация DocumentRetriever.

        :param vector_store: Менеджер векторного хранилища
        :param default_top_k: Количество документов для поиска по умолчанию
        :param tracer: Tracer для трассировки (опционально)
        """
        self.vector_store = vector_store
        self.default_top_k = default_top_k
        self.tracer = tracer

        logger.info(f"Initialized DocumentRetriever with default_top_k={default_top_k}")

    def retrieve(
        self,
        query: str,
        top_k: Optional[int] = None,
        filter: Optional[dict] = None,
        return_scores: bool = True,
    ) -> list[Document]:
        """
        Ищет релевантные документы в векторной БД.

        :param query: Поисковый запрос
        :param top_k: Количество документов для поиска (если None, используется default_top_k)
        :param filter: Фильтр по метаданным (например, {"source": "manual.pdf"})
        :param return_scores: Возвращать оценки схожести (в этом случае возвращается список кортежей)
        :returns: Список найденных документов или список кортежей (Document, score) если return_scores=True
        """
        if top_k is None:
            top_k = self.default_top_k

        trace = self.tracer.get_current_trace() if self.tracer else DummyTrace("no-tracer")

        logger.debug(f"Searching documents for query: {query[:50]}..., top_k={top_k}")

        with trace.start_span(
            name="retriever.search_documents",
            as_type="retriever",
            input=query,
            metadata={
                "top_k": top_k,
                "has_filter": filter is not None,
            },
        ) as span:
            try:
                documents = self.vector_store.search_documents(
                    query=query,
                    k=top_k,
                    filter=filter,
                    return_scores=return_scores,
                )
                logger.info(f"Found {len(documents)} documents")

                source_urls = self.extract_source_urls(documents)

                output = [
                    {
                        "document": document.page_content,
                        "score": score,
                    }
                    for document, score in documents
                ]

                span.set_attributes(
                    {
                        "output": output,
                        "documents_count": len(documents),
                        "sources_count": len(source_urls),
                        "sources": source_urls,
                    }
                )
                if return_scores:
                    return [document for document, _ in documents]
                else:
                    return documents

            except Exception as e:
                span.set_attribute("error_type", type(e).__name__)
                logger.error(f"Failed to retrieve documents: {e}")
                raise

    @staticmethod
    def extract_source_urls(documents: list[Document]) -> list[str]:
        """
        Извлекает source_urls из найденных документов.

        :param documents: Список документов
        :returns: Список уникальных source_urls
        """
        source_urls = []
        seen_urls = set()

        for doc in documents:
            # Если documents содержит кортежи (Document, score), извлекаем Document
            if isinstance(doc, tuple):
                doc = doc[0]

            source_url = doc.metadata.get("source_url")
            if source_url and source_url not in seen_urls:
                source_urls.append(source_url)
                seen_urls.add(source_url)

        return source_urls
