import logging
from typing import Optional

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings

from ..tracing import get_current_span, get_current_trace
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
        embeddings: Embeddings,
        default_top_k: int = 5,
    ):
        """
        Инициализация DocumentRetriever.

        :param vector_store: Менеджер векторного хранилища
        :param embeddings: Объект Embeddings для создания эмбеддингов
        :param default_top_k: Количество документов для поиска по умолчанию
        """
        self.vector_store = vector_store
        self.embeddings = embeddings
        self.default_top_k = default_top_k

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

        Создает структуру трейсов:
        - span: retriever (родительский)
          ├─ span: retriever.embed_query
          └─ span: retriever.search_qdrant

        :param query: Поисковый запрос
        :param top_k: Количество документов для поиска (если None, используется default_top_k)
        :param filter: Фильтр по метаданным (например, {"source": "manual.pdf"})
        :param return_scores: Возвращать оценки схожести (в этом случае возвращается список кортежей)
        :returns: Список найденных документов или список кортежей (Document, score) если return_scores=True
        """
        if top_k is None:
            top_k = self.default_top_k

        trace = get_current_trace()

        logger.debug(f"Searching documents for query: {query[:50]}..., top_k={top_k}")

        metadata = {
            "top_k": top_k,
            "has_filter": filter is not None,
        }

        with trace.start_span(
            name="retriever",
            as_type="retriever",
            input=query,
            metadata=metadata,
        ):
            try:
                query_embedding = None
                with trace.start_span(
                    name="retriever.embed_query",
                    as_type="embedding",
                    input=query,
                    metadata={"query_length": len(query)},
                ) as embed_span:
                    query_embedding = self.embeddings.embed_query(query)
                    embed_span.set_attributes(
                        {
                            "vector_size": len(query_embedding),
                            "output": query_embedding,
                        }
                    )

                documents = None
                with trace.start_span(
                    name="retriever.search_qdrant",
                    as_type="span",
                    input=query[:200],
                    metadata={
                        "top_k": top_k,
                        "has_filter": filter is not None,
                    },
                ) as search_span:
                    documents = self.vector_store.search_by_vector(
                        query_vector=query_embedding,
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

                parent_span = get_current_span()
                if parent_span and parent_span.name == "retriever":
                    parent_span.set_attributes(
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
                parent_span = get_current_span()
                if parent_span and parent_span.name == "retriever":
                    parent_span.set_attribute("error_type", type(e).__name__)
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
            if isinstance(doc, tuple):
                doc = doc[0]

            source_url = doc.metadata.get("source_url")
            if source_url and source_url not in seen_urls:
                source_urls.append(source_url)
                seen_urls.add(source_url)

        return source_urls
