from abc import ABC, abstractmethod
from typing import List, Dict, Any


class BaseLLM(ABC):
    """
    Абстрактный базовый класс для всех моделей LLM.
    Определяет интерфейс для генерации текста и ведения диалога.
    """
    @abstractmethod
    def generate(self, prompt: str, **kwargs) -> str:
        """
        Генерация ответа на одиночный текстовый запрос.

        Args:
            prompt (str): Текст запроса (инструкции, вопрос и т.д.)
            **kwargs: Дополнительные параметры для модели (например, temperature, max_tokens).

        Returns:
            str: Сгенерированный ответ модели.
        """
        pass

    @abstractmethod
    def chat(self, message: List[Dict[str, str]], **kwargs) -> str:
        """
        Ведение диалога в формате Chat API.

        Args:
            messages (List[Dict[str, str]]): История сообщений.
                Формат: [{"role": "user"|"assistant"|"system", "content": "..."}, ...]
            **kwargs: Дополнительные параметры (например, temperature, max_tokens).

        Returns:
            str: Ответ ассистента.
        """
        pass

    @abstractmethod
    def get_model_name(self) -> str:
        """
        Возвращает имя используемой модели.
        """
        pass
