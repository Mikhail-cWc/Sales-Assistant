import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass
class LLMConfig:
    """Конфигурация для LLM."""

    api_key: str
    model: str
    base_url: str
    timeout: int
    max_retries: int


@dataclass
class EmbeddingsConfig:
    """Конфигурация для Embeddings."""

    api_key: str
    model: str
    base_url: str
    timeout: int
    max_retries: int
    vector_size: int


@dataclass
class QdrantConfig:
    """Конфигурация для Qdrant."""

    url: str


@dataclass
class RAGConfig:
    """Конфигурация для RAG пайплайна."""

    default_top_k: int
    cache_enabled: bool
    cache_threshold: float
    score_threshold: float
    relative_threshold: float | None
    score_drop_threshold: float | None


@dataclass
class GRPCConfig:
    """Конфигурация для gRPC сервера."""

    port: int
    max_workers: int


@dataclass
class LangfuseConfig:
    """Конфигурация для Langfuse трассировки."""

    secret_key: str
    public_key: str | None
    host: str
    enabled: bool


@dataclass
class WBConfig:
    """Конфигурация WB General API инструмента новостей."""

    api_token: str
    base_url: str
    timeout_seconds: int
    max_retries: int
    retry_base_delay_seconds: float
    retry_max_delay_seconds: float
    enabled: bool


@dataclass
class WBAnalyticsConfig:
    """Конфигурация WB Analytics API инструмента."""

    analytics_api_token: str
    timeout_seconds: int
    max_retries: int
    retry_base_delay_seconds: float
    retry_max_delay_seconds: float
    enabled: bool


@dataclass
class Config:
    """Общая конфигурация сервиса."""

    llm: LLMConfig
    embeddings: EmbeddingsConfig
    qdrant: QdrantConfig
    rag: RAGConfig
    grpc: GRPCConfig
    langfuse: LangfuseConfig
    wb: WBConfig
    wb_analytics: WBAnalyticsConfig

    @classmethod
    def _load_yaml_config(cls) -> dict[str, Any]:
        """
        Загружает конфигурацию из YAML файла.

        :returns: Словарь с конфигурацией из YAML
        """
        config_path = Path(__file__).parent / "app_config.yaml"
        with open(config_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)

    @classmethod
    def _parse_env_template(cls, value: Any) -> tuple[str | None, str | None]:
        """
        Парсит шаблон вида {{ env('VAR_NAME', 'default_value') }}.

        :param value: Значение из YAML (может быть строкой с шаблоном или обычным значением)
        :returns: Кортеж (env_var_name, default_value) или (None, None) если шаблон не найден
        """
        if not isinstance(value, str):
            return None, None

        pattern_single = r"\{\{\s*env\s*\(\s*[\']([^\']+)[\']\s*,\s*[\']([^\']*)[\']\s*\)\s*\}\}"
        match = re.search(pattern_single, value)
        if match:
            return match.group(1), match.group(2)

        pattern_double = r'\{\{\s*env\s*\(\s*["]([^"]+)["]\s*,\s*["]([^"]*)["]\s*\)\s*\}\}'
        match = re.search(pattern_double, value)
        if match:
            return match.group(1), match.group(2)

        return None, None

    @classmethod
    def _resolve_value(cls, value: Any, value_type: type = str) -> Any:
        """
        Разрешает значение из YAML, обрабатывая шаблоны.

        :param value: Значение из YAML
        :param value_type: Тип значения для преобразования
        :returns: Разрешенное значение с правильным типом
        """
        env_var_name, default_value = cls._parse_env_template(value)

        if env_var_name:
            env_value = os.getenv(env_var_name)
            resolved_value = env_value if env_value is not None else default_value
        else:
            resolved_value = value

        if value_type == bool:
            if isinstance(resolved_value, bool):
                return resolved_value
            return str(resolved_value).lower() == "true"
        elif value_type == int:
            return int(resolved_value)
        elif value_type == float:
            return float(resolved_value)

        return resolved_value

    @classmethod
    def from_env(cls) -> "Config":
        """
        Создает конфигурацию из YAML файла и переменных окружения.

        Переменные окружения имеют приоритет над значениями из YAML.

        :returns: Объект конфигурации
        """
        yaml_config = cls._load_yaml_config()

        llm_config = yaml_config["llm"]
        embeddings_config = yaml_config["embeddings"]
        qdrant_config = yaml_config["qdrant"]
        rag_config = yaml_config["rag"]
        grpc_config = yaml_config["grpc"]
        langfuse_config = yaml_config["langfuse"]
        wb_config = yaml_config["wb"]
        wb_analytics_config = yaml_config["wb_analytics"]

        return cls(
            llm=LLMConfig(
                api_key=cls._resolve_value(llm_config["api_key"], str),
                model=cls._resolve_value(llm_config["model"], str),
                base_url=cls._resolve_value(llm_config["base_url"], str),
                timeout=cls._resolve_value(llm_config["timeout"], int),
                max_retries=cls._resolve_value(llm_config["max_retries"], int),
            ),
            embeddings=EmbeddingsConfig(
                api_key=cls._resolve_value(embeddings_config["api_key"], str),
                model=cls._resolve_value(embeddings_config["model"], str),
                base_url=cls._resolve_value(embeddings_config["base_url"], str),
                timeout=cls._resolve_value(embeddings_config["timeout"], int),
                max_retries=cls._resolve_value(embeddings_config["max_retries"], int),
                vector_size=cls._resolve_value(embeddings_config["vector_size"], int),
            ),
            qdrant=QdrantConfig(
                url=cls._resolve_value(qdrant_config["url"], str),
            ),
            rag=RAGConfig(
                default_top_k=cls._resolve_value(rag_config["default_top_k"], int),
                cache_enabled=cls._resolve_value(rag_config["cache_enabled"], bool),
                cache_threshold=cls._resolve_value(rag_config["cache_threshold"], float),
                score_threshold=cls._resolve_value(rag_config["score_threshold"], float),
                relative_threshold=cls._resolve_value(rag_config["relative_threshold"], float),
                score_drop_threshold=cls._resolve_value(rag_config["score_drop_threshold"], float),
            ),
            grpc=GRPCConfig(
                port=cls._resolve_value(grpc_config["port"], int),
                max_workers=cls._resolve_value(grpc_config["max_workers"], int),
            ),
            langfuse=LangfuseConfig(
                secret_key=cls._resolve_value(langfuse_config["secret_key"], str),
                public_key=cls._resolve_value(langfuse_config["public_key"], str) or None,
                host=cls._resolve_value(langfuse_config["host"], str),
                enabled=cls._resolve_value(langfuse_config["enabled"], bool),
            ),
            wb=WBConfig(
                api_token=cls._resolve_value(wb_config["api_token"], str),
                base_url=cls._resolve_value(wb_config["base_url"], str),
                timeout_seconds=cls._resolve_value(wb_config["timeout_seconds"], int),
                max_retries=cls._resolve_value(wb_config["max_retries"], int),
                retry_base_delay_seconds=cls._resolve_value(
                    wb_config["retry_base_delay_seconds"], float
                ),
                retry_max_delay_seconds=cls._resolve_value(
                    wb_config["retry_max_delay_seconds"], float
                ),
                enabled=cls._resolve_value(wb_config["enabled"], bool),
            ),
            wb_analytics=WBAnalyticsConfig(
                analytics_api_token=cls._resolve_value(
                    wb_analytics_config["analytics_api_token"], str
                ),
                timeout_seconds=cls._resolve_value(
                    wb_analytics_config["timeout_seconds"], int
                ),
                max_retries=cls._resolve_value(wb_analytics_config["max_retries"], int),
                retry_base_delay_seconds=cls._resolve_value(
                    wb_analytics_config["retry_base_delay_seconds"], float
                ),
                retry_max_delay_seconds=cls._resolve_value(
                    wb_analytics_config["retry_max_delay_seconds"], float
                ),
                enabled=cls._resolve_value(wb_analytics_config["enabled"], bool),
            ),
        )
