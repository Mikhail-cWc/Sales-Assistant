import logging
import uuid
from typing import Any, Optional

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from qdrant_client import AsyncQdrantClient, QdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    MatchAny,
    MatchValue,
    PointStruct,
    VectorParams,
)

from .base import VectorStoreManager

logger = logging.getLogger(__name__)


class QdrantVectorStoreManager(VectorStoreManager):
    """
    Реализация VectorStoreManager для Qdrant.

    Работает напрямую с QdrantClient
    """

    def __init__(
        self,
        qdrant_url: str,
        embeddings: Embeddings,
        vector_size: int = 1536,
    ):
        super().__init__(embeddings, vector_size)
        self.qdrant_url = qdrant_url
        self.vector_size = vector_size

        try:
            self.client = QdrantClient(url=qdrant_url)
            self.async_client = AsyncQdrantClient(url=qdrant_url)
            logger.info(f"Connected to Qdrant at {qdrant_url}")
        except Exception as e:
            logger.error(f"Failed to connect to Qdrant: {e}")
            raise

        self._ensure_collections()

    def _ensure_collections(self):
        try:
            collections = self.client.get_collections().collections
            collection_names = {c.name for c in collections}

            collections_to_create = [
                self.COLLECTION_DOCUMENTS,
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

    def _build_filter(self, filter_dict: Optional[dict[str, Any]]) -> Optional[Filter]:
        if not filter_dict:
            return None

        conditions = []
        for key, value in filter_dict.items():
            if isinstance(value, list):
                conditions.append(FieldCondition(key=key, match=MatchAny(any=value)))
            else:
                conditions.append(FieldCondition(key=key, match=MatchValue(value=value)))

        return Filter(must=conditions) if conditions else None

    async def search_by_vector(
        self,
        query_vector: list[float],
        k: int = 5,
        filter: Optional[dict[str, Any]] = None,
        return_scores: bool = False,
    ) -> list[Document]:
        try:
            qdrant_filter = self._build_filter(filter)

            search_result = await self.async_client.search(
                collection_name=self.COLLECTION_DOCUMENTS,
                query_vector=query_vector,
                limit=k,
                query_filter=qdrant_filter,
                with_payload=True,
                with_vectors=False,
            )

            documents = []
            for result in search_result:
                payload = result.payload.copy()
                page_content = payload.pop("page_content", "")
                score = result.score
                doc = Document(page_content=page_content, metadata=payload)
                documents.append((doc, score))

            if return_scores:
                return documents
            else:
                return [doc for doc, _ in documents]
        except Exception as e:
            logger.error(f"Failed to search documents by vector: {e}")
            raise

    async def add_documents(
        self,
        documents: list[Document],
        embeddings: Embeddings,
        source: Optional[str] = None,
        tags: Optional[list[str]] = None,
        metadata: Optional[dict[str, Any]] = None,
    ) -> list[str]:
        try:
            enriched_docs = []
            custom_ids = []

            for doc in documents:
                doc_metadata = doc.metadata.copy()

                custom_id = doc_metadata.get("id")
                if custom_id:
                    custom_ids.append(custom_id)
                else:
                    custom_ids.append(None)

                if source:
                    doc_metadata["source"] = source
                if tags:
                    existing_tags = doc_metadata.get("tags", [])
                    if isinstance(existing_tags, list):
                        doc_metadata["tags"] = list(set(existing_tags + tags))
                    else:
                        doc_metadata["tags"] = tags
                if metadata:
                    existing_metadata = doc_metadata.get("metadata", {})
                    if isinstance(existing_metadata, dict):
                        existing_metadata.update(metadata)
                        doc_metadata["metadata"] = existing_metadata
                    else:
                        doc_metadata["metadata"] = metadata

                if "tags" in doc_metadata:
                    doc_metadata["tag"] = doc_metadata["tags"]

                enriched_doc = Document(page_content=doc.page_content, metadata=doc_metadata)
                enriched_docs.append(enriched_doc)

            texts = [doc.page_content for doc in enriched_docs]
            embeddings_list = await embeddings.embed_documents(texts)

            points = []
            returned_ids = []

            for i, doc in enumerate(enriched_docs):
                embedding = embeddings_list[i]

                point_id = custom_ids[i] if custom_ids[i] else str(uuid.uuid4())
                returned_ids.append(point_id)

                try:
                    uuid_obj = uuid.UUID(point_id)
                    final_id = str(uuid_obj)
                except (ValueError, TypeError):
                    final_id = abs(hash(point_id)) % (2**63)

                payload = doc.metadata.copy()
                payload["page_content"] = doc.page_content

                if i == 0:
                    logger.info(f"Sample payload keys: {list(payload.keys())}")
                    logger.info(
                        f"Sample payload sample (first 3 keys): {dict(list(payload.items())[:3])}"
                    )

                point = PointStruct(
                    id=final_id,
                    vector=embedding,
                    payload=payload,
                )
                points.append(point)

            await self.async_client.upsert(
                collection_name=self.COLLECTION_DOCUMENTS,
                points=points,
            )

            logger.info(f"Added {len(returned_ids)} documents to '{self.COLLECTION_DOCUMENTS}'")

            if points:
                sample_id = points[0].id
                try:
                    result = await self.async_client.retrieve(
                        collection_name=self.COLLECTION_DOCUMENTS,
                        ids=[sample_id],
                        with_payload=True,
                    )
                    if result:
                        logger.info(
                            f"Verified saved payload keys: {list(result[0].payload.keys())}"
                        )
                        logger.info(
                            f"Verified saved payload sample: {dict(list(result[0].payload.items())[:3])}"
                        )
                except Exception as e:
                    logger.warning(f"Could not verify saved data: {e}")

            return returned_ids
        except Exception as e:
            logger.error(f"Failed to add documents: {e}")
            raise

