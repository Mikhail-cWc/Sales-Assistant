"""
Модуль с реализациями векторных хранилищ.
"""

from .base import VectorStoreManager
from .qdrant import QdrantVectorStoreManager

__all__ = ["VectorStoreManager", "QdrantVectorStoreManager"]
