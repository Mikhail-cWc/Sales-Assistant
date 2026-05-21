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


def create_stock_snapshot_tool(
    factory: WBServiceFactory,
    *,
    session_tool_cache: SessionToolCache,
    ttl_seconds: int,
):
    @tool
    async def stock_snapshot(
        nm_ids: Annotated[
            Optional[list[int]],
            "Фильтр по артикулам WB (nmId). Оставь None для всех товаров.",
        ] = None,
        date_from: Annotated[
            Optional[str],
            "Дата остатков в формате YYYY-MM-DD. По умолчанию — сегодня по МСК.",
        ] = None,
    ) -> str:
        """
        Текущие остатки товаров на складах WB.
        Используй когда нужно узнать «сколько штук осталось на складе», «есть ли товар в наличии».
        ВНИМАНИЕ: выполняется 30–120 секунд — предупреди пользователя об ожидании.
        Для комплексной диагностики одного товара (воронка + остатки + поиск) используй product_diagnose.
        """
        user_context = get_current_wb_user_context()
        cache_scope = current_session_cache_scope(user_context)
        cache_args = {"nm_ids": nm_ids, "date_from": date_from}
        if cache_scope is not None:
            session_id, user_id = cache_scope
            cached = await session_tool_cache.get(
                session_id=session_id,
                user_id=user_id,
                tool_name="stock_snapshot",
                tool_args=cache_args,
            )
            if cached is not None:
                return json.dumps(with_session_cache_meta(cached, hit=True), ensure_ascii=False)

        try:
            service = factory.for_current_user().analytics_service
            result = await service.stock_snapshot(nm_ids=nm_ids, date_from=date_from)
            if cache_scope is not None and is_session_cacheable_result(result):
                session_id, user_id = cache_scope
                await session_tool_cache.set(
                    session_id=session_id,
                    user_id=user_id,
                    tool_name="stock_snapshot",
                    tool_args=cache_args,
                    value=result,
                    ttl_seconds=ttl_seconds,
                )
            return json.dumps(with_session_cache_meta(result, hit=False), ensure_ascii=False)
        except MissingWBUserContextError as exc:
            return _missing_context_error("stock_snapshot", exc)
        except Exception as exc:
            logger.exception("stock_snapshot tool error")
            return _internal_error("stock_snapshot", exc)

    return stock_snapshot


def create_product_diagnose_tool(
    factory: WBServiceFactory,
    *,
    session_tool_cache: SessionToolCache,
    ttl_seconds: int,
):
    @tool
    async def product_diagnose(
        nm_id: Annotated[int, "Артикул WB (nmId) одного товара."],
        selected_period: Annotated[
            Optional[dict],
            'Период: {"start": "YYYY-MM-DD", "end": "YYYY-MM-DD"}. По умолчанию: последние 7 дней по МСК.',
        ] = None,
        include_search: Annotated[
            bool,
            "Включать поисковую аналитику (требует Jam-подписку). По умолчанию True.",
        ] = True,
    ) -> str:
        """
        Комплексная диагностика одного товара: воронка продаж + остатки на складе + поисковая аналитика.
        Используй когда нужен полный срез по конкретному товару за один вызов.
        Требует точный nmId; если неизвестен — сначала вызови product_search.
        ВНИМАНИЕ: выполняется 30–120 секунд — предупреди пользователя об ожидании.
        status=partial → часть данных недоступна, используй то что есть.
        """
        user_context = get_current_wb_user_context()
        cache_scope = current_session_cache_scope(user_context)
        cache_args = {
            "nm_id": nm_id,
            "selected_period": selected_period,
            "include_search": include_search,
        }
        if cache_scope is not None:
            session_id, user_id = cache_scope
            cached = await session_tool_cache.get(
                session_id=session_id,
                user_id=user_id,
                tool_name="product_diagnose",
                tool_args=cache_args,
            )
            if cached is not None:
                return json.dumps(with_session_cache_meta(cached, hit=True), ensure_ascii=False)

        try:
            service = factory.for_current_user().analytics_service
            result = await service.product_diagnose(
                nm_id=nm_id,
                selected_period=selected_period,
                include_search=include_search,
            )
            if cache_scope is not None and is_session_cacheable_result(result):
                session_id, user_id = cache_scope
                await session_tool_cache.set(
                    session_id=session_id,
                    user_id=user_id,
                    tool_name="product_diagnose",
                    tool_args=cache_args,
                    value=result,
                    ttl_seconds=ttl_seconds,
                )
            return json.dumps(with_session_cache_meta(result, hit=False), ensure_ascii=False)
        except MissingWBUserContextError as exc:
            return _missing_context_error("product_diagnose", exc)
        except Exception as exc:
            logger.exception("product_diagnose tool error")
            return _internal_error("product_diagnose", exc)

    return product_diagnose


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
