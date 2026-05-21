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


def create_product_events_calendar_tool(
    factory: WBServiceFactory,
    *,
    session_tool_cache: SessionToolCache,
    ttl_seconds: int,
):
    @tool
    async def product_events_calendar(
        nm_id: Annotated[int, "Артикул WB (nmId) товара."],
        start_date: Annotated[
            Optional[str],
            "Начало периода в формате YYYY-MM-DD. По умолчанию: 30 дней назад.",
        ] = None,
        end_date: Annotated[
            Optional[str],
            "Конец периода в формате YYYY-MM-DD. По умолчанию: сегодня.",
        ] = None,
    ) -> str:
        """
        Календарь событий карточки товара: что продавец делал с карточкой за период.
        Показывает изменения фото, цены, описания, SEO-тегов, поставки, акции, штрафы.

        Используй для объяснения причин просадки в динамике воронки продаж:
        1. Вызови funnel_history чтобы увидеть когда и насколько упали метрики.
        2. Вызови product_events_calendar за тот же период.
        3. Сопоставь дату события с началом просадки — это и есть вероятная причина.

        Если nmId неизвестен — сначала вызови product_search.
        """
        user_context = get_current_wb_user_context()
        cache_scope = current_session_cache_scope(user_context)
        cache_args = {"nm_id": nm_id, "start_date": start_date, "end_date": end_date}

        if cache_scope is not None:
            session_id, user_id = cache_scope
            cached = await session_tool_cache.get(
                session_id=session_id,
                user_id=user_id,
                tool_name="product_events_calendar",
                tool_args=cache_args,
            )
            if cached is not None:
                return json.dumps(with_session_cache_meta(cached, hit=True), ensure_ascii=False)

        try:
            service = factory.for_current_user().analytics_service
            result = await service.product_events_calendar(
                nm_id=nm_id,
                start_date=start_date,
                end_date=end_date,
            )
            if cache_scope is not None and is_session_cacheable_result(result):
                session_id, user_id = cache_scope
                await session_tool_cache.set(
                    session_id=session_id,
                    user_id=user_id,
                    tool_name="product_events_calendar",
                    tool_args=cache_args,
                    value=result,
                    ttl_seconds=ttl_seconds,
                )
            return json.dumps(with_session_cache_meta(result, hit=False), ensure_ascii=False)
        except MissingWBUserContextError as exc:
            return _missing_context_error("product_events_calendar", exc)
        except Exception as exc:
            logger.exception("product_events_calendar tool error")
            return _internal_error("product_events_calendar", exc)

    return product_events_calendar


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


__all__ = ["create_product_events_calendar_tool"]
