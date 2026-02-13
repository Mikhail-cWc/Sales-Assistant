import logging
from typing import Optional

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings

from ..vectore_store.base import VectorStoreManager

logger = logging.getLogger(__name__)


class DocumentRetriever:
    """Класс для поиска релевантных документов в векторной базе данных."""

    def __init__(
        self,
        vector_store: VectorStoreManager,
        embeddings: Embeddings,
        default_top_k: int = 7,
    ):
        """
        :param vector_store: Менеджер векторного хранилища
        :param embeddings: Объект Embeddings для создания эмбеддингов
        :param default_top_k: Количество документов для поиска по умолчанию
        """
        self.vector_store = vector_store
        self.embeddings = embeddings
        self.default_top_k = default_top_k
        logger.info(f"Initialized DocumentRetriever with default_top_k={default_top_k}")

    async def retrieve(
        self,
        query: str,
        top_k: Optional[int] = None,
        filter: Optional[dict] = None,
        score_threshold: Optional[float] = None,
    ) -> list[tuple[Document, float]]:
        """
        Ищет релевантные документы в векторной БД.

        :param query: Поисковый запрос
        :param top_k: Количество документов для поиска
        :param filter: Фильтр по метаданным
        :param score_threshold: Минимальный порог similarity score (0.0-1.0)
        :returns: Список кортежей (document, score)
        """
        if top_k is None:
            top_k = self.default_top_k

        logger.debug(f"Searching documents for query: {query[:50]}..., top_k={top_k}")

        query_embedding = await self.embeddings.embed_query(query)

        documents_with_scores = await self.vector_store.search_by_vector(
            query_vector=query_embedding,
            k=top_k,
            filter=filter,
            return_scores=True,
        )

        if score_threshold is not None:
            before_count = len(documents_with_scores)
            documents_with_scores = [
                (doc, score) for doc, score in documents_with_scores
                if score >= score_threshold
            ]
            logger.info(
                f"Score filtering: {before_count} -> {len(documents_with_scores)} "
                f"(threshold={score_threshold})"
            )

        logger.info(f"Found {len(documents_with_scores)} documents")
        return documents_with_scores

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
