from dataclasses import dataclass, field
from typing import Any

from langchain_core.documents import Document

from .message import Message


@dataclass
class RAGRequest:
    """
    Запрос для RAG пайплайна.

    :param query: Поисковый запрос пользователя
    :param context: История сообщений (TODO: реализовать для будущей поддержки)
    :param top_k: Количество документов для поиска (по умолчанию 5)
    :param user_id: Идентификатор пользователя
    :param session_id: Идентификатор сессии
    """

    query: str
    context: list[Message] = field(default_factory=list)
    top_k: int = 5
    user_id: str = ""
    session_id: str = ""


@dataclass
class RAGContext:
    """
    Контекст для генерации ответа.

    :param documents: Найденные документы из векторной БД
    :param messages: История сообщений (TODO: реализовать для будущей поддержки)
    """

    documents: list[Document] = field(default_factory=list)
    messages: list[Message] = field(default_factory=list)


@dataclass
class RAGResponse:
    """
    Ответ от RAG пайплайна.

    :param content: Сгенерированный текст ответа
    :param sources: Список URL источников найденных документов
    :param metadata: Дополнительные метаданные ответа
    """

    content: str
    sources: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
