from abc import abstractmethod
from typing import List

from langchain_core.embeddings import Embeddings


class BaseEmbeddings(Embeddings):
    """
    Абстрактный базовый класс для всех моделей эмбеддингов.
    Наследуется от LangChain Embeddings для совместимости.
    Определяет интерфейс для векторизации текста.
    Все методы асинхронные.
    """

    @abstractmethod
    async def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """
        Асинхронная векторизация списка документов.

        :param texts: Список текстов для векторизации
        :returns: Список векторов эмбеддингов
        """
        pass

    @abstractmethod
    async def embed_query(self, text: str) -> List[float]:
        """
        Асинхронная векторизация одиночного запроса.

        :param text: Текст запроса для векторизации
        :returns: Вектор эмбеддинга
        """
        pass

    @abstractmethod
    def get_model_name(self) -> str:
        """
        Возвращает имя используемой модели эмбеддингов.

        :returns: Имя модели
        """
        pass

    @abstractmethod
    async def get_vector_size(self) -> int:
        """
        Возвращает размерность вектора эмбеддингов.

        :returns: Размерность вектора
        """
        pass
