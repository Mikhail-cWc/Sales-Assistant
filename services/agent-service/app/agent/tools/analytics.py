import json
import logging
from typing import Annotated, Any, Optional

from langchain_core.tools import tool

from .session_cache import (
    SessionToolCache,
    current_session_cache_scope,
    is_session_cacheable_result,
    with_session_cache_meta,
)
from ...integrations.wb import MissingWBUserContextError, WBServiceFactory, get_current_wb_user_context

logger = logging.getLogger(__name__)


def create_analytics_tool(
    factory: WBServiceFactory,
    *,
    session_tool_cache: SessionToolCache,
    ttl_seconds: int,
):

    @tool
    async def analytics(
        action: Annotated[
            str,
            (
                "Тип аналитического запроса. Допустимые значения: "
                "funnel_overview, funnel_history, search_overview, "
                "search_texts, search_orders, stock_snapshot, product_diagnose."
            ),
        ],
        nm_ids: Annotated[
            Optional[list[int]],
            (
                "Артикулы WB (nmId). "
                "funnel_history: 1-20 шт. "
                "search_texts, search_orders, product_diagnose: ровно 1 шт."
            ),
        ] = None,
        selected_period: Annotated[
            Optional[dict],
            'Период: {"start": "YYYY-MM-DD", "end": "YYYY-MM-DD"}. '
            "По умолчанию: последние 7 дней по МСК.",
        ] = None,
        past_period: Annotated[
            Optional[dict],
            "Период сравнения (тот же формат). По умолчанию: 7 дней перед selected_period.",
        ] = None,
        search_texts: Annotated[
            Optional[list[str]],
            "Поисковые запросы для search_orders (1-30 шт., период ≤ 7 дней).",
        ] = None,
        include_search: Annotated[
            bool,
            "Для product_diagnose: включать поисковую аналитику (требует Jam).",
        ] = True,
        date_from: Annotated[
            Optional[str],
            "Для stock_snapshot: дата YYYY-MM-DD. По умолчанию сегодня МСК.",
        ] = None,
        limit: Annotated[int, "Количество записей (по умолчанию 50)."] = 50,
        offset: Annotated[int, "Смещение пагинации (по умолчанию 0)."] = 0,
    ) -> str:
        """
        Аналитика продавца Wildberries. Используй для вопросов о:
        - Метриках карточек (просмотры, корзины, заказы, выкупаемость): funnel_overview
        - Динамике метрик по дням: funnel_history (nm_ids обязателен, 1-20 шт.)
        - Поисковом отчёте (требует Jam-подписку): search_overview
        - Топ запросов по товару (Jam): search_texts (nm_ids=[1 артикул])
        - Заказах по запросам (Jam, ≤7 дней): search_orders (nm_ids=[1], search_texts)
        - Текущих остатках на складе: stock_snapshot
        - Диагностике одного товара (воронка+остатки+поиск): product_diagnose (nm_ids=[1])

        Важно:
        - analytics работает по известным карточкам продавца и ожидает точные nmId;
        - если пользователь назвал товар словами, "мою карточку", артикул продавца или кусок названия,
          но nmId неизвестен, сначала вызови product_search и только потом analytics.

        ВНИМАНИЕ: WB Analytics API имеет жёсткий rate limit (3 req/min, 20s между запросами).
        stock_snapshot и product_diagnose выполняются 30–120 секунд — предупреди пользователя об ожидании.

        status=capability_unavailable → Jam недоступен, сообщи пользователю честно.
        status=validation_error → проверь параметры.
        """
        user_context = get_current_wb_user_context()
        cache_scope = current_session_cache_scope(user_context)
        cache_args = {
            "action": action,
            "nm_ids": nm_ids,
            "selected_period": selected_period,
            "past_period": past_period,
            "search_texts": search_texts,
            "include_search": include_search,
            "date_from": date_from,
            "limit": limit,
            "offset": offset,
        }
        if cache_scope is not None:
            session_id, user_id = cache_scope
            cached = await session_tool_cache.get(
                session_id=session_id,
                user_id=user_id,
                tool_name="analytics",
                tool_args=cache_args,
            )
            if cached is not None:
                return json.dumps(with_session_cache_meta(cached, hit=True), ensure_ascii=False)

        try:
            service = factory.for_current_user().analytics_service
            result = await _dispatch(
                service, action, nm_ids, selected_period, past_period,
                search_texts, include_search, date_from, limit, offset,
            )
            if cache_scope is not None and is_session_cacheable_result(result):
                session_id, user_id = cache_scope
                await session_tool_cache.set(
                    session_id=session_id,
                    user_id=user_id,
                    tool_name="analytics",
                    tool_args=cache_args,
                    value=result,
                    ttl_seconds=ttl_seconds,
                )
            return json.dumps(with_session_cache_meta(result, hit=False), ensure_ascii=False)
        except MissingWBUserContextError as exc:
            return json.dumps(
                with_session_cache_meta({
                    "status": "validation_error",
                    "action": action,
                    "summary": str(exc),
                    "data": None,
                    "warnings": [],
                    "errors": [{"code": "missing_user_context", "message": str(exc)}],
                    "meta": {
                        "cache_hit": False,
                        "capabilities": {},
                    },
                }, hit=False),
                ensure_ascii=False,
            )
        except Exception as exc:
            logger.exception("Unexpected analytics tool error for action=%s", action)
            return json.dumps(
                with_session_cache_meta({
                    "status": "upstream_error",
                    "action": action,
                    "summary": f"Внутренняя ошибка: {exc}",
                    "data": None,
                    "warnings": [],
                    "errors": [{"code": "internal_error", "message": str(exc)}],
                    "meta": {},
                }, hit=False),
                ensure_ascii=False,
            )

    return analytics


def _validation_error_envelope(action: str, message: str) -> dict:
    return {
        "status": "validation_error",
        "action": action,
        "summary": message,
        "data": None,
        "warnings": [],
        "errors": [{"code": "validation_error", "message": message}],
        "meta": {},
    }


def _single_nm_id(nm_ids: list[int] | None, action: str) -> int | dict:
    if not nm_ids or len(nm_ids) != 1:
        return _validation_error_envelope(action, f"{action} requires exactly 1 nm_id")
    return nm_ids[0]


async def _dispatch(
    service: Any,
    action: str,
    nm_ids, selected_period, past_period,
    search_texts, include_search, date_from, limit, offset,
) -> dict:
    if action == "funnel_overview":
        return await service.funnel_overview(
            selected_period=selected_period, past_period=past_period,
            nm_ids=nm_ids, limit=limit, offset=offset,
        )
    elif action == "funnel_history":
        if not nm_ids or len(nm_ids) == 0 or len(nm_ids) > 20:
            return _validation_error_envelope("funnel_history", "nm_ids must contain 1..20 items")
        return await service.funnel_history(
            nm_ids=nm_ids, selected_period=selected_period,
        )
    elif action == "search_overview":
        return await service.search_overview(
            current_period=selected_period, past_period=past_period,
            nm_ids=nm_ids, limit=limit, offset=offset,
        )
    elif action == "search_texts":
        nm_id = _single_nm_id(nm_ids, "search_texts")
        if isinstance(nm_id, dict):
            return nm_id
        return await service.search_texts(
            nm_id=nm_id, current_period=selected_period, limit=limit, offset=offset,
        )
    elif action == "search_orders":
        nm_id = _single_nm_id(nm_ids, "search_orders")
        if isinstance(nm_id, dict):
            return nm_id
        if not search_texts or len(search_texts) > 30:
            return _validation_error_envelope("search_orders", "search_texts must contain 1..30 items")
        return await service.search_orders(
            nm_id=nm_id, search_texts=search_texts, current_period=selected_period,
            limit=limit, offset=offset,
        )
    elif action == "stock_snapshot":
        return await service.stock_snapshot(nm_ids=nm_ids, date_from=date_from)
    elif action == "product_diagnose":
        nm_id = _single_nm_id(nm_ids, "product_diagnose")
        if isinstance(nm_id, dict):
            return nm_id
        return await service.product_diagnose(
            nm_id=nm_id, selected_period=selected_period, include_search=include_search,
        )
    else:
        return _validation_error_envelope(action, f"Unknown action: {action}")
