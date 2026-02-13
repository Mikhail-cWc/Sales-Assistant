"""
Модуль с сущностями для RAG сервиса.
"""

from .cache import CacheEntry
from .message import Message, MessageRole
from .rag import RAGContext, RAGRequest, RAGResponse

__all__ = [
    "Message",
    "MessageRole",
    "CacheEntry",
    "RAGRequest",
    "RAGResponse",
    "RAGContext",
]
