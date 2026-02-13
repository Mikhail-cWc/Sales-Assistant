"""
Модуль с реализациями моделей эмбеддингов.
"""

from .base import BaseEmbeddings
from .openai_compatible import OpenAICompatibleEmbeddings

__all__ = ["BaseEmbeddings", "OpenAICompatibleEmbeddings"]
