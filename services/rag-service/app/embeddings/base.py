from abc import ABC, abstractmethod
from typing import List

from langchain_core.embeddings import Embeddings


class BaseEmbeddings(ABC, Embeddings):
    """
    Абстрактный базовый класс для всех моделей эмбеддингов.
    Наследуется от LangChain Embeddings для совместимости.
    Определяет интерфейс для векторизации текста.
    """

    @abstractmethod
    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """
        Векторизует список документов.

        :param texts: Список текстов для векторизации
        :returns: Список векторов эмбеддингов
        """
        pass

    @abstractmethod
    def embed_query(self, text: str) -> List[float]:
        """
        Векторизует одиночный запрос.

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
    def get_vector_size(self) -> int:
        """
        Возвращает размерность вектора эмбеддингов.

        :returns: Размерность вектора
        """
        pass
