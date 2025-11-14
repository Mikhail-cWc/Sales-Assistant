from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class GenerationConfig:
    """
    Конфигурация для генерации текста LLM.

    :param temperature: Температура генерации (0.0-2.0)
    :param max_tokens: Максимальное количество токенов в ответе
    :param top_p: Nucleus sampling параметр (0.0-1.0)
    :param top_k: Top-k sampling параметр
    :param frequency_penalty: Штраф за частоту токенов (-2.0 до 2.0)
    :param presence_penalty: Штраф за присутствие токенов (-2.0 до 2.0)
    :param stop: Список стоп-слов для завершения генерации
    :param stream: Включить стриминг ответа
    :param extra: Дополнительные параметры специфичные для провайдера
    """

    temperature: Optional[float] = None
    max_tokens: Optional[int] = None
    top_p: Optional[float] = None
    top_k: Optional[int] = None
    frequency_penalty: Optional[float] = None
    presence_penalty: Optional[float] = None
    stop: Optional[list[str]] = None
    stream: Optional[bool] = None
    extra: dict[str, Any] = field(default_factory=dict)

    def to_kwargs(self) -> dict[str, Any]:
        """
        Преобразует конфигурацию в словарь kwargs для передачи в LLM.

        :returns: Словарь с параметрами генерации
        """
        kwargs: dict[str, Any] = {}

        if self.temperature is not None:
            kwargs["temperature"] = self.temperature
        if self.max_tokens is not None:
            kwargs["max_tokens"] = self.max_tokens
        if self.top_p is not None:
            kwargs["top_p"] = self.top_p
        if self.top_k is not None:
            kwargs["top_k"] = self.top_k
        if self.frequency_penalty is not None:
            kwargs["frequency_penalty"] = self.frequency_penalty
        if self.presence_penalty is not None:
            kwargs["presence_penalty"] = self.presence_penalty
        if self.stop is not None:
            kwargs["stop"] = self.stop
        if self.stream is not None:
            kwargs["stream"] = self.stream

        kwargs.update(self.extra)

        return kwargs


@dataclass
class LLMResponse:
    """
    Ответ от LLM модели.

    :param content: Текст ответа
    :param model: Имя модели, которая сгенерировала ответ
    :param usage: Информация об использовании токенов (опционально)
    :param finish_reason: Причина завершения генерации (опционально)
    :param metadata: Дополнительные метаданные ответа
    """

    content: str
    model: Optional[str] = None
    usage: Optional[dict[str, int]] = None
    finish_reason: Optional[str] = None
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def prompt_tokens(self) -> Optional[int]:
        """
        Количество токенов в промпте.
        """
        return self.usage.get("prompt_tokens") if self.usage else None

    @property
    def completion_tokens(self) -> Optional[int]:
        """
        Количество токенов в ответе.
        """
        return self.usage.get("completion_tokens") if self.usage else None

    @property
    def total_tokens(self) -> Optional[int]:
        """
        Общее количество токенов.
        """
        return self.usage.get("total_tokens") if self.usage else None
