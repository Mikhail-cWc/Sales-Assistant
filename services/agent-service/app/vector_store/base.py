from abc import ABC, abstractmethod
from typing import Any, Optional

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings


class VectorStoreManager(ABC):
    """
    Абстрактный базовый класс для работы с векторными хранилищами.
    Определяет интерфейс для работы с документами.
    """

    COLLECTION_DOCUMENTS = "documents"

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

