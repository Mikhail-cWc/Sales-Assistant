from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Optional

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings

from ..models.cache import CacheEntry


class VectorStoreManager(ABC):
    """
    Абстрактный базовый класс для работы с векторными хранилищами.
    Определяет интерфейс для работы с документами и кэшем.
    """

    COLLECTION_DOCUMENTS = "documents"
    COLLECTION_SEMANTIC_CACHE = "semantic_cache"

    @abstractmethod
    def __init__(self, embeddings: Embeddings, vector_size: int = 1536):
        """
        Инициализация менеджера векторных хранилищ.

        :param embeddings: LangChain Embeddings объект для векторизации
        :param vector_size: Размерность вектора эмбеддингов (по умолчанию 1536 для OpenAI)
        """
        pass

    @abstractmethod
    async def add_documents(
        self,
        documents: list[Document],
        embeddings: Embeddings,
        source: Optional[str] = None,
        tags: Optional[list[str]] = None,
        metadata: Optional[dict[str, Any]] = None,
    ) -> list[str]:
        """
        Асинхронное добавление документов в коллекцию documents.

        Документы должны содержать в метаданных следующую структуру чанка:
        - id: Уникальный идентификатор чанка (str)
        - text: Текст чанка (хранится в page_content)
        - section_title: Заголовок секции (str)
        - chunk_index: Индекс чанка (int)
        - source: Источник документа (str)
        - source_url: URL источника (str)
        - tags: Список тегов (list[str])
        - links: Список ссылок в формате JSON строки (str)
        - metadata: Дополнительные метаданные (dict), включая:
          - language: Язык документа (str)
          - updatedAt: Дата обновления (str, ISO format)
          - createdAt: Дата создания (str, ISO format)

        :param documents: Список LangChain Document объектов с полной структурой чанка в метаданных
        :param embeddings: Объект Embeddings для создания эмбеддингов документов
        :param source: Источник чанка (переопределяет source из метаданных документа, если указан)
        :param tags: Теги чанка (объединяются с тегами из метаданных документа, если указаны)
        :param metadata: Дополнительные метаданные (объединяются с метаданными документа)
        :returns: Список ID добавленных документов (используются ID из метаданных, если доступны)
        """
        pass

    @abstractmethod
    async def search_by_vector(
        self,
        query_vector: list[float],
        k: int = 5,
        filter: Optional[dict[str, Any]] = None,
        return_scores: bool = False,
    ) -> list[Document]:
        """
        Асинхронный поиск похожих документов по готовому вектору запроса.

        :param query_vector: Готовый вектор эмбеддинга запроса
        :param k: Количество результатов
        :param filter: Фильтр по метаданным (например, {"source": "manual.pdf"})
        :param return_scores: Возвращать оценки схожести
        :returns: Список найденных документов
        """
        pass

    @abstractmethod
    async def add_to_cache(
        self,
        embeddings: Embeddings,
        entry: CacheEntry | None = None,
        query_text: str | None = None,
        response: str | None = None,
        timestamp: Optional[datetime] = None,
    ) -> str:
        """
        Асинхронное добавление записи в semantic_cache.

        :param embeddings: Объект Embeddings для создания эмбеддинга запроса
        :param entry: Объект CacheEntry (приоритет над отдельными параметрами)
        :type entry: CacheEntry | None
        :param query_text: Текст запроса пользователя (если entry не указан)
        :type query_text: str | None
        :param response: Ответ от RAG (если entry не указан)
        :type response: str | None
        :param timestamp: Время создания (по умолчанию текущее время)
        :type timestamp: Optional[datetime]
        :returns: ID добавленной записи
        :rtype: str
        """
        pass

    @abstractmethod
    async def search_cache(
        self,
        embeddings: Embeddings,
        query: str,
        k: int = 1,
        score_threshold: Optional[float] = None,
    ) -> Optional[CacheEntry]:
        """
        Асинхронный поиск в semantic_cache похожего запроса.

        :param embeddings: Объект Embeddings для создания эмбеддинга запроса
        :param query: Поисковый запрос
        :type query: str
        :param k: Количество результатов
        :type k: int
        :param score_threshold: Минимальный порог схожести (0-1)
        :type score_threshold: Optional[float]
        :returns: Объект CacheEntry или None если не найдено
        :rtype: Optional[CacheEntry]
        """
        pass

    @abstractmethod
    async def clear_cache(self) -> None:
        """
        Асинхронно очищает semantic_cache.
        """
        pass
