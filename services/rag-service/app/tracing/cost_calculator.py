"""
Утилиты для расчета стоимости использования LLM и embeddings.

Содержит цены для популярных моделей и функции для расчета стоимости
на основе usage данных.
"""

import logging
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

# Цены в USD за 1M токенов (актуально на декабрь 2024)
# Источник: openrouter.ai/docs/pricing
MODEL_PRICING = {
    # OpenAI GPT-4
    "gpt-4": {"prompt": 30.0, "completion": 60.0},
    "gpt-4-turbo": {"prompt": 10.0, "completion": 30.0},
    "gpt-4o": {"prompt": 2.5, "completion": 10.0},
    "gpt-4o-mini": {"prompt": 0.15, "completion": 0.6},
    # Claude
    "claude-3-opus": {"prompt": 15.0, "completion": 75.0},
    "claude-3-sonnet": {"prompt": 3.0, "completion": 15.0},
    "claude-3-haiku": {"prompt": 0.25, "completion": 1.25},
    "claude-3-5-sonnet": {"prompt": 3.0, "completion": 15.0},
    # Embeddings (per 1M tokens)
    "text-embedding-3-small": {"embedding": 0.02},
    "text-embedding-3-large": {"embedding": 0.13},
    "text-embedding-ada-002": {"embedding": 0.10},
}


def calculate_llm_cost(
    model: str,
    usage: Dict[str, Any],
) -> Optional[Dict[str, float]]:
    """
    Рассчитывает стоимость LLM запроса.

    :param model: Имя модели
    :param usage: Словарь с usage данными (prompt_tokens, completion_tokens)
    :returns: Словарь с расчетом стоимости или None
    """
    if not usage or not model:
        return None

    # Извлекаем токены
    prompt_tokens = usage.get("prompt_tokens", 0)
    completion_tokens = usage.get("completion_tokens", 0)

    if not prompt_tokens and not completion_tokens:
        return None

    # Нормализуем имя модели (убираем префиксы провайдеров)
    normalized_model = model.lower()
    for prefix in ["openai/", "anthropic/", "google/"]:
        normalized_model = normalized_model.replace(prefix, "")

    # Ищем цены для модели или близкой модели
    pricing = None
    if normalized_model in MODEL_PRICING:
        pricing = MODEL_PRICING[normalized_model]
    else:
        # Пытаемся найти по частичному совпадению
        for model_key in MODEL_PRICING:
            if model_key in normalized_model:
                pricing = MODEL_PRICING[model_key]
                break

    if not pricing:
        logger.debug(f"No pricing information for model: {model}")
        return None

    # Рассчитываем стоимость
    prompt_cost = (prompt_tokens / 1_000_000) * pricing.get("prompt", 0)
    completion_cost = (completion_tokens / 1_000_000) * pricing.get("completion", 0)
    total_cost = prompt_cost + completion_cost

    return {
        "prompt_cost_usd": round(prompt_cost, 6),
        "completion_cost_usd": round(completion_cost, 6),
        "total_cost_usd": round(total_cost, 6),
        "currency": "USD",
    }


def calculate_embedding_cost(
    model: str,
    usage: Dict[str, Any],
) -> Optional[Dict[str, float]]:
    """
    Рассчитывает стоимость embeddings запроса.

    :param model: Имя модели
    :param usage: Словарь с usage данными (total_tokens)
    :returns: Словарь с расчетом стоимости или None
    """
    if not usage or not model:
        return None

    total_tokens = usage.get("total_tokens", 0)
    if not total_tokens:
        return None

    # Нормализуем имя модели
    normalized_model = model.lower()
    for prefix in ["openai/", "text-embedding-"]:
        normalized_model = normalized_model.replace(prefix, "")

    # Ищем цены для модели
    pricing = None
    for model_key in MODEL_PRICING:
        if "embedding" in model_key and normalized_model in model_key:
            pricing = MODEL_PRICING[model_key]
            break

    if not pricing:
        logger.debug(f"No pricing information for embedding model: {model}")
        return None

    # Рассчитываем стоимость
    cost = (total_tokens / 1_000_000) * pricing.get("embedding", 0)

    return {
        "embedding_cost_usd": round(cost, 6),
        "total_cost_usd": round(cost, 6),
        "currency": "USD",
    }


def format_cost_details(cost_info: Optional[Dict[str, float]]) -> str:
    """
    Форматирует информацию о стоимости для логирования.

    :param cost_info: Словарь с информацией о стоимости
    :returns: Отформатированная строка
    """
    if not cost_info:
        return "Cost: N/A"

    if "prompt_cost_usd" in cost_info:
        return (
            f"Cost: ${cost_info['total_cost_usd']:.6f} "
            f"(prompt: ${cost_info['prompt_cost_usd']:.6f}, "
            f"completion: ${cost_info['completion_cost_usd']:.6f})"
        )
    else:
        return f"Cost: ${cost_info['total_cost_usd']:.6f}"
