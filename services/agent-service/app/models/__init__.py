"""
Модуль с сущностями для RAG сервиса.
"""

from .message import Message, MessageRole
from .rag import RAGContext, RAGRequest, RAGResponse

__all__ = [
    "Message",
    "MessageRole",
    "RAGRequest",
    "RAGResponse",
    "RAGContext",
]
