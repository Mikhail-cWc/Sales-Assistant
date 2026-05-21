import json
import logging
from typing import Annotated, Optional

from langchain_core.tools import tool

from ...integrations.wb import (
    MissingWBUserContextError,
    WBServiceFactory,
    get_current_wb_user_context,
)
from .session_cache import (
    SessionToolCache,
    current_session_cache_scope,
    is_session_cacheable_result,
    with_session_cache_meta,
)

logger = logging.getLogger(__name__)


def create_funnel_overview_tool(
    factory: WBServiceFactory,
    *,
    session_tool_cache: SessionToolCache,
    ttl_seconds: int,
):
    @tool
    async def funnel_overview(
        selected_period: Annotated[
            Optional[dict],
            'Период: {"start": "YYYY-MM-DD", "end": "YYYY-MM-DD"}. По умолчанию: последние 7 дней по МСК.',
        ] = None,
        past_period: Annotated[
            Optional[dict],
            "Период сравнения (тот же формат). По умолчанию: 7 дней перед selected_period.",
        ] = None,
        nm_ids: Annotated[
            Optional[list[int]],
            "Фильтр по артикулам WB (nmId). Оставь None чтобы получить данные по всем карточкам.",
        ] = None,
        limit: Annotated[int, "Количество карточек в ответе (по умолчанию 50)."] = 50,
        offset: Annotated[int, "Смещение пагинации (по умолчанию 0)."] = 0,
    ) -> str:
        """
        Сводная воронка продаж по карточкам продавца за период: просмотры, корзины, заказы, выкуп.
        Позволяет сравнить два периода. Используй когда нужен снапшот метрик по всем или конкретным карточкам.
        Если нужна динамика по дням — используй funnel_history вместо этого инструмента.
        """
        user_context = get_current_wb_user_context()
        cache_scope = current_session_cache_scope(user_context)
        cache_args = {
            "selected_period": selected_period,
            "past_period": past_period,
            "nm_ids": nm_ids,
            "limit": limit,
            "offset": offset,
        }
        if cache_scope is not None:
            session_id, user_id = cache_scope
            cached = await session_tool_cache.get(
                session_id=session_id,
                user_id=user_id,
                tool_name="funnel_overview",
                tool_args=cache_args,
            )
            if cached is not None:
                return json.dumps(with_session_cache_meta(cached, hit=True), ensure_ascii=False)

        try:
            service = factory.for_current_user().analytics_service
            result = await service.funnel_overview(
                selected_period=selected_period,
                past_period=past_period,
                nm_ids=nm_ids,
                limit=limit,
                offset=offset,
            )
            if cache_scope is not None and is_session_cacheable_result(result):
                session_id, user_id = cache_scope
                await session_tool_cache.set(
                    session_id=session_id,
                    user_id=user_id,
                    tool_name="funnel_overview",
                    tool_args=cache_args,
                    value=result,
                    ttl_seconds=ttl_seconds,
                )
            return json.dumps(with_session_cache_meta(result, hit=False), ensure_ascii=False)
        except MissingWBUserContextError as exc:
            return _missing_context_error("funnel_overview", exc)
        except Exception as exc:
            logger.exception("funnel_overview tool error")
            return _internal_error("funnel_overview", exc)

    return funnel_overview


def create_funnel_history_tool(
    factory: WBServiceFactory,
    *,
    session_tool_cache: SessionToolCache,
    ttl_seconds: int,
):
    @tool
    async def funnel_history(
        nm_ids: Annotated[
            list[int],
            "Артикулы WB (nmId), 1–20 штук. Обязательный параметр.",
        ],
        selected_period: Annotated[
            Optional[dict],
            'Период: {"start": "YYYY-MM-DD", "end": "YYYY-MM-DD"}. По умолчанию: последние 7 дней по МСК.',
        ] = None,
        limit: Annotated[int, "Количество записей в ответе (по умолчанию 20)."] = 20,
        offset: Annotated[int, "Смещение пагинации (по умолчанию 0)."] = 0,
    ) -> str:
        """
        Динамика метрик воронки (просмотры, корзины, заказы) по дням для 1–20 конкретных товаров.
        Используй когда нужно увидеть тренд или объяснить изменение показателей во времени.
        Требует точные nmId; если nmId неизвестен — сначала вызови product_search.
        Для снапшота без разбивки по дням используй funnel_overview.
        """
        user_context = get_current_wb_user_context()
        cache_scope = current_session_cache_scope(user_context)
        cache_args = {
            "nm_ids": nm_ids,
            "selected_period": selected_period,
            "limit": limit,
            "offset": offset,
        }
        if cache_scope is not None:
            session_id, user_id = cache_scope
            cached = await session_tool_cache.get(
                session_id=session_id,
                user_id=user_id,
                tool_name="funnel_history",
                tool_args=cache_args,
            )
            if cached is not None:
                return json.dumps(with_session_cache_meta(cached, hit=True), ensure_ascii=False)

        try:
            service = factory.for_current_user().analytics_service
            result = await service.funnel_history(
                nm_ids=nm_ids,
                selected_period=selected_period,
            )
            if cache_scope is not None and is_session_cacheable_result(result):
                session_id, user_id = cache_scope
                await session_tool_cache.set(
                    session_id=session_id,
                    user_id=user_id,
                    tool_name="funnel_history",
                    tool_args=cache_args,
                    value=result,
                    ttl_seconds=ttl_seconds,
                )
            return json.dumps(with_session_cache_meta(result, hit=False), ensure_ascii=False)
        except MissingWBUserContextError as exc:
            return _missing_context_error("funnel_history", exc)
        except Exception as exc:
            logger.exception("funnel_history tool error")
            return _internal_error("funnel_history", exc)

    return funnel_history


def _missing_context_error(action: str, exc: Exception) -> str:
    return json.dumps(
        {
            "status": "validation_error",
            "action": action,
            "summary": str(exc),
            "data": None,
            "warnings": [],
            "errors": [{"code": "missing_user_context", "message": str(exc)}],
            "meta": {"cache_hit": False, "session_cache_hit": False, "capabilities": {}},
        },
        ensure_ascii=False,
    )


def _internal_error(action: str, exc: Exception) -> str:
    return json.dumps(
        {
            "status": "upstream_error",
            "action": action,
            "summary": f"Внутренняя ошибка: {exc}",
            "data": None,
            "warnings": [],
            "errors": [{"code": "internal_error", "message": str(exc)}],
            "meta": {"cache_hit": False, "session_cache_hit": False},
        },
        ensure_ascii=False,
    )
