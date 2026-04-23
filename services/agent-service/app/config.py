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
class WBRedisConfig:
    """Конфигурация Redis backend для tenant-aware WB cache."""

    url: str


@dataclass
class WBCacheTTLConfig:
    """TTL-настройки WB cache."""

    catalog_seconds: int
    news_seconds: int
    analytics_seconds: int
    capability_seconds: int
    task_status_seconds: int


@dataclass
class SecurityConfig:
    """Конфигурация Security Guard."""

    enabled: bool
    patterns_path: str
    classifier_model: str
    classifier_api_key: str
    classifier_base_url: str
    classifier_timeout: int


@dataclass
class WBIntegrationConfig:
    """Единая конфигурация WB integration layer."""

    enabled: bool
    api_token: str
    timeout_seconds: int
    max_retries: int
    retry_base_delay_seconds: float
    retry_max_delay_seconds: float
    cache_backend: str
    redis: WBRedisConfig
    cache_ttl: WBCacheTTLConfig
    source_mode: str


@dataclass
class Config:
    """Общая конфигурация сервиса."""

    llm: LLMConfig
    embeddings: EmbeddingsConfig
    qdrant: QdrantConfig
    rag: RAGConfig
    grpc: GRPCConfig
    langfuse: LangfuseConfig
    wb_integration: WBIntegrationConfig
    security: SecurityConfig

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

        security_config = yaml_config["security"]
        llm_config = yaml_config["llm"]
        embeddings_config = yaml_config["embeddings"]
        qdrant_config = yaml_config["qdrant"]
        rag_config = yaml_config["rag"]
        grpc_config = yaml_config["grpc"]
        langfuse_config = yaml_config["langfuse"]
        wb_integration_config = yaml_config["wb_integration"]
        wb_redis_config = wb_integration_config["redis"]
        wb_cache_ttl_config = wb_integration_config["cache_ttl"]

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
            wb_integration=WBIntegrationConfig(
                enabled=cls._resolve_value(wb_integration_config["enabled"], bool),
                api_token=cls._resolve_value(wb_integration_config["api_token"], str),
                timeout_seconds=cls._resolve_value(
                    wb_integration_config["timeout_seconds"], int
                ),
                max_retries=cls._resolve_value(wb_integration_config["max_retries"], int),
                retry_base_delay_seconds=cls._resolve_value(
                    wb_integration_config["retry_base_delay_seconds"], float
                ),
                retry_max_delay_seconds=cls._resolve_value(
                    wb_integration_config["retry_max_delay_seconds"], float
                ),
                cache_backend=cls._resolve_value(
                    wb_integration_config["cache_backend"], str
                ),
                redis=WBRedisConfig(
                    url=cls._resolve_value(wb_redis_config["url"], str),
                ),
                cache_ttl=WBCacheTTLConfig(
                    catalog_seconds=cls._resolve_value(
                        wb_cache_ttl_config["catalog_seconds"], int
                    ),
                    news_seconds=cls._resolve_value(
                        wb_cache_ttl_config["news_seconds"], int
                    ),
                    analytics_seconds=cls._resolve_value(
                        wb_cache_ttl_config["analytics_seconds"], int
                    ),
                    capability_seconds=cls._resolve_value(
                        wb_cache_ttl_config["capability_seconds"], int
                    ),
                    task_status_seconds=cls._resolve_value(
                        wb_cache_ttl_config["task_status_seconds"], int
                    ),
                ),
                source_mode=cls._resolve_value(
                    wb_integration_config["source_mode"], str
                ),
            ),
            security=SecurityConfig(
                enabled=cls._resolve_value(security_config["enabled"], bool),
                patterns_path=cls._resolve_value(security_config["patterns_path"], str),
                classifier_model=cls._resolve_value(security_config["classifier_model"], str),
                classifier_api_key=cls._resolve_value(security_config["classifier_api_key"], str),
                classifier_base_url=cls._resolve_value(security_config["classifier_base_url"], str),
                classifier_timeout=cls._resolve_value(security_config["classifier_timeout"], int),
            ),
        )
