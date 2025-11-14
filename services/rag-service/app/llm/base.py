from abc import ABC, abstractmethod
from typing import Generator

from ..models.llm import GenerationConfig, LLMResponse
from ..models.message import Message


class BaseLLM(ABC):
    """
    Абстрактный базовый класс для всех моделей LLM.
    Определяет интерфейс для генерации текста и ведения диалога.
    """

    @abstractmethod
    def generate(
        self, prompt: str, config: GenerationConfig | None = None, **kwargs
    ) -> LLMResponse:
        """
        Генерация ответа на одиночный текстовый запрос.

        :param prompt: Текст запроса (инструкции, вопрос и т.д.)
        :param config: Конфигурация генерации (опционально)
        :param kwargs: Дополнительные параметры для модели (переопределяют config)
        :returns: Ответ модели с метаданными
        """
        pass

    @abstractmethod
    def generate_stream(
        self, prompt: str, config: GenerationConfig | None = None, **kwargs
    ) -> Generator[str, None, None]:
        """
        Генерация ответа с потоковой передачей.

        :param prompt: Текст запроса (инструкции, вопрос и т.д.)
        :param config: Конфигурация генерации (опционально)
        :param kwargs: Дополнительные параметры для модели (переопределяют config)
        :returns: Генератор чанков текста
        """
        pass

    @abstractmethod
    def chat(
        self,
        messages: list[Message],
        config: GenerationConfig | None = None,
        **kwargs,
    ) -> LLMResponse:
        """
        Ведение диалога в формате Chat API.

        :param messages: История сообщений
        :param config: Конфигурация генерации (опционально)
        :param kwargs: Дополнительные параметры (переопределяют config)
        :returns: Ответ ассистента с метаданными
        """
        pass

    @abstractmethod
    def chat_stream(
        self,
        messages: list[Message],
        config: GenerationConfig | None = None,
        **kwargs,
    ) -> Generator[str, None, None]:
        """
        Ведение диалога в формате Chat API с потоковой передачей.

        :param messages: История сообщений
        :param config: Конфигурация генерации (опционально)
        :param kwargs: Дополнительные параметры (переопределяют config)
        :returns: Генератор чанков текста
        """
        pass

    @abstractmethod
    def get_model_name(self) -> str:
        """
        Возвращает имя используемой модели.

        :returns: Имя модели
        """
        pass
