import json
import logging
from typing import Annotated, Optional

from langchain_core.tools import tool

from ...integrations.wb.analytics_service import WBAnalyticsService

logger = logging.getLogger(__name__)


def create_analytics_tool(service: WBAnalyticsService):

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

        status=capability_unavailable → Jam недоступен, сообщи пользователю честно.
        status=validation_error → проверь параметры.
        """
        try:
            result = await _dispatch(
                service, action, nm_ids, selected_period, past_period,
                search_texts, include_search, date_from, limit, offset,
            )
            return json.dumps(result, ensure_ascii=False)
        except Exception as exc:
            logger.exception("Unexpected analytics tool error for action=%s", action)
            return json.dumps({
                "status": "upstream_error",
                "action": action,
                "summary": f"Внутренняя ошибка: {exc}",
                "data": None,
                "warnings": [],
                "errors": [{"code": "internal_error", "message": str(exc)}],
                "meta": {},
            }, ensure_ascii=False)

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
    service: WBAnalyticsService,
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
