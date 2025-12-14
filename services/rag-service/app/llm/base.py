from abc import ABC, abstractmethod
from typing import AsyncGenerator, Optional

from ..models.llm import GenerationConfig, LLMResponse
from ..models.message import Message


class BaseLLM(ABC):
    """
    Абстрактный базовый класс для всех моделей LLM.
    Определяет интерфейс для генерации текста и ведения диалога.
    Все методы асинхронные.
    """

    @abstractmethod
    async def generate(
        self, prompt: str, config: Optional[GenerationConfig] = None, **kwargs
    ) -> LLMResponse:
        """
        Асинхронная генерация ответа на одиночный текстовый запрос.

        :param prompt: Текст запроса (инструкции, вопрос и т.д.)
        :param config: Конфигурация генерации (опционально)
        :param kwargs: Дополнительные параметры для модели (переопределяют config)
        :returns: Ответ модели с метаданными
        """
        pass

    @abstractmethod
    async def generate_stream(
        self, prompt: str, config: Optional[GenerationConfig] = None, **kwargs
    ) -> AsyncGenerator[str, None]:
        """
        Асинхронная генерация ответа с потоковой передачей.

        :param prompt: Текст запроса (инструкции, вопрос и т.д.)
        :param config: Конфигурация генерации (опционально)
        :param kwargs: Дополнительные параметры для модели (переопределяют config)
        :yields: Чанки текста
        """
        pass

    @abstractmethod
    async def chat(
        self,
        messages: list[Message],
        config: Optional[GenerationConfig] = None,
        **kwargs,
    ) -> LLMResponse:
        """
        Асинхронное ведение диалога в формате Chat API.

        :param messages: История сообщений
        :param config: Конфигурация генерации (опционально)
        :param kwargs: Дополнительные параметры (переопределяют config)
        :returns: Ответ ассистента с метаданными
        """
        pass

    @abstractmethod
    async def chat_stream(
        self,
        messages: list[Message],
        config: Optional[GenerationConfig] = None,
        **kwargs,
    ) -> AsyncGenerator[str, None]:
        """
        Асинхронное ведение диалога в формате Chat API с потоковой передачей.

        :param messages: История сообщений
        :param config: Конфигурация генерации (опционально)
        :param kwargs: Дополнительные параметры (переопределяют config)
        :yields: Чанки текста
        """
        pass

    @abstractmethod
    def get_model_name(self) -> str:
        """
        Возвращает имя используемой модели.

        :returns: Имя модели
        """
        pass
