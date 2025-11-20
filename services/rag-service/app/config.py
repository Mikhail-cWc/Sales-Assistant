import os
from dataclasses import dataclass


@dataclass
class LLMConfig:
    """Конфигурация для LLM."""

    api_key: str
    model: str = "gpt-4o"
    base_url: str = "https://openrouter.ai/api/v1"
    timeout: int = 60
    max_retries: int = 3


@dataclass
class EmbeddingsConfig:
    """Конфигурация для Embeddings."""

    api_key: str
    model: str = "text-embedding-3-small"
    base_url: str = "https://api.openai.com/v1"
    timeout: int = 60
    max_retries: int = 3
    vector_size: int = 1536


@dataclass
class QdrantConfig:
    """Конфигурация для Qdrant."""

    url: str = "http://localhost:6333"


@dataclass
class RAGConfig:
    """Конфигурация для RAG пайплайна."""

    default_top_k: int = 5
    cache_enabled: bool = False
    cache_threshold: float = 0.85


@dataclass
class GRPCConfig:
    """Конфигурация для gRPC сервера."""

    port: int = 50051
    max_workers: int = 10


@dataclass
class Config:
    """Общая конфигурация сервиса."""

    llm: LLMConfig
    embeddings: EmbeddingsConfig
    qdrant: QdrantConfig
    rag: RAGConfig
    grpc: GRPCConfig

    @classmethod
    def from_env(cls) -> "Config":
        """
        Создает конфигурацию из переменных окружения.

        :returns: Объект конфигурации
        """
        return cls(
            llm=LLMConfig(
                api_key=os.getenv("LLM_API_KEY", ""),
                model=os.getenv("LLM_MODEL", "gpt-4o"),
                base_url=os.getenv("LLM_BASE_URL", "https://openrouter.ai/api/v1"),
                timeout=int(os.getenv("LLM_TIMEOUT", "60")),
                max_retries=int(os.getenv("LLM_MAX_RETRIES", "3")),
            ),
            embeddings=EmbeddingsConfig(
                api_key=os.getenv("EMBEDDINGS_API_KEY", ""),
                model=os.getenv("EMBEDDINGS_MODEL", "text-embedding-3-small"),
                base_url=os.getenv("EMBEDDINGS_BASE_URL", "https://api.openai.com/v1"),
                timeout=int(os.getenv("EMBEDDINGS_TIMEOUT", "60")),
                max_retries=int(os.getenv("EMBEDDINGS_MAX_RETRIES", "3")),
                vector_size=int(os.getenv("EMBEDDINGS_VECTOR_SIZE", "1536")),
            ),
            qdrant=QdrantConfig(
                url=os.getenv("QDRANT_URL", "http://localhost:6333"),
            ),
            rag=RAGConfig(
                default_top_k=int(os.getenv("RAG_DEFAULT_TOP_K", "5")),
                cache_enabled=os.getenv("RAG_CACHE_ENABLED", "false").lower() == "true",
                cache_threshold=float(os.getenv("RAG_CACHE_THRESHOLD", "0.85")),
            ),
            grpc=GRPCConfig(
                port=int(os.getenv("GRPC_PORT", "50051")),
                max_workers=int(os.getenv("GRPC_MAX_WORKERS", "10")),
            ),
        )
