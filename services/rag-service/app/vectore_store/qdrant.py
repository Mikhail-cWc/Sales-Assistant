import logging
from datetime import datetime
from typing import Any, Optional

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_qdrant import QdrantVectorStore
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams

from ..models.cache import CacheEntry
from .base import VectorStoreManager

logger = logging.getLogger(__name__)


class QdrantVectorStoreManager(VectorStoreManager):
    """
    Реализация VectorStoreManager для Qdrant.
    """

    def __init__(self, qdrant_url: str, embeddings: Embeddings, vector_size: int = 1536):
        super().__init__(embeddings, vector_size)
        self.qdrant_url = qdrant_url
        self.embeddings = embeddings
        self.vector_size = vector_size

        try:
            self.client = QdrantClient(url=qdrant_url)
            logger.info(f"Connected to Qdrant at {qdrant_url}")
        except Exception as e:
            logger.error(f"Failed to connect to Qdrant: {e}")
            raise

        self._ensure_collections()

        self.documents_store = QdrantVectorStore(
            client=self.client,
            collection_name=self.COLLECTION_DOCUMENTS,
            embedding=embeddings,
        )

        self.cache_store = QdrantVectorStore(
            client=self.client,
            collection_name=self.COLLECTION_SEMANTIC_CACHE,
            embedding=embeddings,
        )

    def _ensure_collections(self):
        try:
            collections = self.client.get_collections().collections
            collection_names = {c.name for c in collections}

            collections_to_create = [
                self.COLLECTION_DOCUMENTS,
                self.COLLECTION_SEMANTIC_CACHE,
            ]

            for collection_name in collections_to_create:
                if collection_name not in collection_names:
                    self.client.create_collection(
                        collection_name=collection_name,
                        vectors_config=VectorParams(
                            size=self.vector_size, distance=Distance.COSINE
                        ),
                    )
                    logger.info(f"Collection '{collection_name}' created")
                else:
                    logger.info(f"Collection '{collection_name}' already exists")
        except Exception as e:
            logger.error(f"Failed to ensure collections: {e}")
            raise

    def add_documents(
        self,
        documents: list[Document],
        source: Optional[str] = None,
        tags: Optional[list[str]] = None,
        metadata: Optional[dict[str, Any]] = None,
    ) -> list[str]:
        enriched_docs = []
        for doc in documents:
            doc_metadata = doc.metadata.copy()

            if source:
                doc_metadata["source"] = source
            if tags:
                doc_metadata["tag"] = tags
            if metadata:
                doc_metadata["metadata"] = metadata

            enriched_doc = Document(page_content=doc.page_content, metadata=doc_metadata)
            enriched_docs.append(enriched_doc)

        try:
            ids = self.documents_store.add_documents(enriched_docs)
            logger.info(f"Added {len(ids)} documents to '{self.COLLECTION_DOCUMENTS}'")
            return ids
        except Exception as e:
            logger.error(f"Failed to add documents: {e}")
            raise

    def search_documents(
        self, query: str, k: int = 5, filter: Optional[dict[str, Any]] = None
    ) -> list[Document]:
        try:
            if filter:
                return self.documents_store.similarity_search(query, k=k, filter=filter)
            return self.documents_store.similarity_search(query, k=k)
        except Exception as e:
            logger.error(f"Failed to search documents: {e}")
            raise

    def search_documents_with_score(
        self, query: str, k: int = 5, filter: Optional[dict[str, Any]] = None
    ) -> list[tuple[Document, float]]:
        try:
            if filter:
                return self.documents_store.similarity_search_with_score(query, k=k, filter=filter)
            return self.documents_store.similarity_search_with_score(query, k=k)
        except Exception as e:
            logger.error(f"Failed to search documents with score: {e}")
            raise

    def add_to_cache(
        self,
        entry: CacheEntry | None = None,
        query_text: str | None = None,
        response: str | None = None,
        timestamp: Optional[datetime] = None,
    ) -> str:

        if entry is not None:
            cache_entry = entry
        else:
            if query_text is None or response is None:
                raise ValueError(
                    "Either 'entry' must be provided, or both 'query_text' and 'response'"
                )
            if timestamp is None:
                timestamp = datetime.utcnow()
            cache_entry = CacheEntry(
                query_text=query_text,
                response=response,
                timestamp=timestamp,
            )

        doc = Document(
            page_content=cache_entry.query_text,
            metadata={
                "query_text": cache_entry.query_text,
                "response": cache_entry.response,
                "timestamp": cache_entry.timestamp.isoformat(),
            },
        )

        try:
            ids = self.cache_store.add_documents([doc])
            logger.info(f"Added entry to '{self.COLLECTION_SEMANTIC_CACHE}'")
            entry_id = ids[0] if ids else None
            if entry_id:
                cache_entry.entry_id = entry_id
            return entry_id
        except Exception as e:
            logger.error(f"Failed to add to cache: {e}")
            raise

    def search_cache(
        self, query: str, k: int = 1, score_threshold: Optional[float] = None
    ) -> Optional[CacheEntry]:
        try:
            results = self.cache_store.similarity_search_with_score(query, k=k)

            if not results:
                return None

            doc, score = results[0]

            if score_threshold is not None and score < score_threshold:
                logger.debug(f"Cache hit score {score} below threshold {score_threshold}")
                return None

            data = {
                "query_text": doc.metadata.get("query_text", ""),
                "response": doc.metadata.get("response", ""),
                "timestamp": doc.metadata.get("timestamp"),
                "score": score,
            }
            return CacheEntry.from_dict(data)
        except Exception as e:
            logger.error(f"Failed to search cache: {e}")
            return None

    def clear_cache(self) -> None:
        try:
            self.client.delete_collection(self.COLLECTION_SEMANTIC_CACHE)
            logger.info(f"Deleted collection '{self.COLLECTION_SEMANTIC_CACHE}'")
            # Пересоздаём коллекцию
            self._ensure_collections()
            # Переинициализируем store
            self.cache_store = QdrantVectorStore(
                client=self.client,
                collection_name=self.COLLECTION_SEMANTIC_CACHE,
                embedding=self.embeddings,
            )
        except Exception as e:
            logger.error(f"Failed to clear cache: {e}")
            raise
