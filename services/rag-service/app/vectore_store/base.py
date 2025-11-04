from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, List, Optional

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings


class VectorStoreManager(ABC):
    """
    Абстрактный базовый класс для работы с векторными хранилищами.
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
    def add_documents(
        self,
        documents: List[Document],
        source: Optional[str] = None,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> List[str]:
        """
        Добавляет документы в коллекцию documents.

        :param documents: Список LangChain Document объектов
        :param source: Источник чанка (имя страницы или документа)
        :param tags: Теги чанка
        :param metadata: Дополнительные метаданные (language, last_updated, version)
        :returns: Список ID добавленных документов
        """
        pass

    @abstractmethod
    def search_documents(
        self, query: str, k: int = 5, filter: Optional[Dict[str, Any]] = None
    ) -> List[Document]:
        """
        Поиск похожих документов в коллекции documents.

        :param query: Поисковый запрос
        :param k: Количество результатов
        :param filter: Фильтр по метаданным (например, {"source": "manual.pdf"})
        :returns: Список найденных документов
        """
        pass

    @abstractmethod
    def search_documents_with_score(
        self, query: str, k: int = 5, filter: Optional[Dict[str, Any]] = None
    ) -> List[tuple[Document, float]]:
        """
        Поиск документов с оценкой схожести.

        :param query: Поисковый запрос
        :param k: Количество результатов
        :param filter: Фильтр по метаданным (например, {"source": "manual.pdf"})
        :returns: Список кортежей (Document, score)
        """
        pass

    @abstractmethod
    def add_to_cache(
        self, query_text: str, response: str, timestamp: Optional[datetime] = None
    ) -> str:
        """
        Добавляет запись в semantic_cache.

        :param query_text: Текст запроса пользователя
        :param response: Ответ от RAG
        :param timestamp: Время создания (по умолчанию текущее время)
        :returns: ID добавленной записи
        """
        pass

    @abstractmethod
    def search_cache(
        self, query: str, k: int = 1, score_threshold: Optional[float] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Ищет в semantic_cache похожий запрос.

        :param query: Поисковый запрос
        :param k: Количество результатов
        :param score_threshold: Минимальный порог схожести (0-1)
        :returns: Словарь с query_text, response, timestamp или None если не найдено
        """
        pass

    @abstractmethod
    def clear_cache(self) -> None:
        """
        Очищает semantic_cache.
        """
        pass
