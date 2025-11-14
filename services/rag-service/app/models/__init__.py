"""
Модуль с сущностями для RAG сервиса.
"""

from .cache import CacheEntry
from .document import DocumentMetadata
from .llm import GenerationConfig, LLMResponse
from .message import Message, MessageRole

__all__ = [
    "Message",
    "MessageRole",
    "GenerationConfig",
    "LLMResponse",
    "CacheEntry",
    "DocumentMetadata",
]
