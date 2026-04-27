import logging
from typing import Any

from ..context import WBUserContext
from ..errors import WBAnalyticsError
from ..transport import WBTransport, WBTransportError
from .base import WBDataSource

logger = logging.getLogger(__name__)

_CARDS_LIST_FILTER = {"withPhoto": -1}


class _ProdProviderBase:
    def __init__(self, transport: WBTransport, user_context: WBUserContext) -> None:
        self._transport = transport
        self._user_context = user_context

    @property
    def source(self) -> WBDataSource:
        return "prod"

    def _request_context(self) -> dict[str, Any]:
        return {
            "user_id": self._user_context.user_id,
            "session_id": self._user_context.session_id,
            "token_fingerprint": self._user_context.token_fingerprint,
            "wb_source": self.source,
        }


class ProdNewsProvider(_ProdProviderBase):
    async def fetch_seller_news_data(self, from_date: str) -> dict[str, Any]:
        logger.info("WB provider execution", extra={**self._request_context(), "wb_domain": "news"})
        seller_info = await self._transport.call(
            endpoint="/api/v1/seller-info",
            operation="seller_info",
            request_context=self._request_context(),
            call=self._transport.sdk.general.get_seller_info,
        )

        news_response = await self._transport.call(
            endpoint="/api/communications/v2/news",
            operation="seller_news",
            request_context=self._request_context(),
            call=lambda: self._transport.sdk.general.get_news(from_date),
        )
        news_items = [
            {
                "id": getattr(item, "id", None),
                "date": getattr(item, "date", None),
                "header": getattr(item, "header", None),
                "content": getattr(item, "content", None),
                "types": [
                    {"id": getattr(news_type, "id", None), "name": getattr(news_type, "name", None)}
                    for news_type in getattr(item, "types", []) or []
                ],
            }
            for item in getattr(news_response, "data", []) or []
        ]

        return {
            "seller": {
                "name": getattr(seller_info, "name", None),
                "sid": str(getattr(seller_info, "sid", "")) or None,
                "tin": getattr(seller_info, "tin", None),
                "tradeMark": getattr(seller_info, "tradeMark", None),
            },
            "news": {"data": news_items},
            "limits": {},
            "errors": [],
            "capabilities": {"seller_news": True},
        }


class ProdContentProvider(_ProdProviderBase):
    async def load_all_cards(self, limit: int = 100) -> list[dict[str, Any]]:
        logger.info(
            "WB provider execution", extra={**self._request_context(), "wb_domain": "content"}
        )
        all_cards: list[dict[str, Any]] = []
        cursor: dict[str, Any] = {"limit": limit}

        while True:
            settings = {"cursor": cursor, "filter": _CARDS_LIST_FILTER}
            resp = await self._transport.call(
                endpoint="/content/v2/get/cards/list",
                operation="content_cards_list",
                request_context=self._request_context(),
                call=lambda: self._transport.sdk.content.get_cards_list(settings),
            )

            if resp.error or not resp.data:
                break

            cards: list[dict] = resp.data if isinstance(resp.data, list) else []
            if not cards:
                break

            for card in cards:
                all_cards.append(
                    {
                        "nm_id": card.get("nmID"),
                        "title": card.get("title", ""),
                        "vendor_code": card.get("vendorCode", ""),
                        "subject_name": card.get("subjectName", ""),
                        "brand": card.get("brand", ""),
                    }
                )

            if len(cards) < limit:
                break

            if not resp.cursor:
                break
            cursor = {
                "updatedAt": resp.cursor.get("updatedAt"),
                "nmID": resp.cursor.get("nmID"),
                "limit": limit,
            }

        return all_cards


class ProdAnalyticsProvider(_ProdProviderBase):
    async def get_sales_funnel_products(
        self,
        selected_period: dict[str, str],
        past_period: dict[str, str] | None = None,
        nm_ids: list[int] | None = None,
        brand_names: list[str] | None = None,
        subject_ids: list[int] | None = None,
        tag_ids: list[int] | None = None,
        order_by: dict | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> dict[str, Any]:
        logger.info(
            "WB provider execution", extra={**self._request_context(), "wb_domain": "analytics"}
        )

        async def _call():
            return await self._transport.sdk.analytics.get_sales_funnel_products(
                selected_period,
                past_period=past_period,
                nm_ids=nm_ids,
                brand_names=brand_names,
                subject_ids=subject_ids,
                tag_ids=tag_ids,
                order_by=order_by,
                limit=limit,
                offset=offset,
            )

        try:
            resp = await self._transport.call(
                endpoint="/api/v1/analytics/funnel/products",
                operation="analytics_funnel_products",
                request_context=self._request_context(),
                call=_call,
            )
        except WBTransportError as exc:
            raise WBAnalyticsError(**exc.__dict__) from exc
        return {"data": resp.data, "total": resp.total, "cursor": resp.cursor}

    async def get_sales_funnel_products_history(
        self,
        selected_period: dict[str, str],
        nm_ids: list[int],
        aggregation_level: str = "day",
    ) -> dict[str, Any]:
        try:
            resp = await self._transport.call(
                endpoint="/api/v1/analytics/funnel/history",
                operation="analytics_funnel_history",
                request_context=self._request_context(),
                call=lambda: self._transport.sdk.analytics.get_sales_funnel_products_history(
                    selected_period,
                    nm_ids,
                    aggregation_level=aggregation_level,
                ),
            )
        except WBTransportError as exc:
            raise WBAnalyticsError(**exc.__dict__) from exc
        return {"data": resp.data}

    async def get_search_report(
        self,
        current_period: dict[str, str],
        past_period: dict[str, str] | None = None,
        nm_ids: list[int] | None = None,
        subject_ids: list[int] | None = None,
        brand_names: list[str] | None = None,
        tag_ids: list[int] | None = None,
        order_by: dict | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> dict[str, Any]:
        _order_by = order_by or {"field": "orders", "mode": "desc"}
        try:
            resp = await self._transport.call(
                endpoint="/api/v1/analytics/search-report",
                operation="analytics_search_report",
                request_context=self._request_context(),
                call=lambda: self._transport.sdk.analytics.get_search_report(
                    current_period,
                    _order_by,
                    limit,
                    offset,
                    past_period=past_period,
                    nm_ids=nm_ids,
                    subject_ids=subject_ids,
                    brand_names=brand_names,
                    tag_ids=tag_ids,
                ),
                capability_name="search_jam",
            )
        except WBTransportError as exc:
            raise WBAnalyticsError(**exc.__dict__) from exc
        return {"data": resp.data, "total": resp.total}

    async def get_search_report_product_search_texts(
        self,
        nm_id: int,
        current_period: dict[str, str],
        limit: int = 20,
        offset: int = 0,
    ) -> dict[str, Any]:
        payload = {"nmID": nm_id, "period": current_period, "limit": limit, "offset": offset}
        try:
            resp = await self._transport.call(
                endpoint="/api/v1/analytics/search-report/texts",
                operation="analytics_search_texts",
                request_context=self._request_context(),
                call=lambda: self._transport.sdk.analytics.get_search_report_product_search_texts(
                    payload
                ),
                capability_name="search_jam",
            )
        except WBTransportError as exc:
            raise WBAnalyticsError(**exc.__dict__) from exc
        return {"data": resp.data}

    async def get_search_report_product_orders(
        self,
        nm_id: int,
        search_texts: list[str],
        current_period: dict[str, str],
        limit: int = 20,
        offset: int = 0,
    ) -> dict[str, Any]:
        payload = {
            "nmID": nm_id,
            "searchTexts": search_texts,
            "period": current_period,
            "limit": limit,
            "offset": offset,
        }
        try:
            resp = await self._transport.call(
                endpoint="/api/v1/analytics/search-report/orders",
                operation="analytics_search_orders",
                request_context=self._request_context(),
                call=lambda: self._transport.sdk.analytics.get_search_report_product_orders(
                    payload
                ),
                capability_name="search_jam",
            )
        except WBTransportError as exc:
            raise WBAnalyticsError(**exc.__dict__) from exc
        return {"data": resp.data}

    async def get_stocks_products(
        self,
        current_period: dict[str, str],
        nm_ids: list[int] | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> dict[str, Any]:
        try:
            resp = await self._transport.call(
                endpoint="/api/v1/analytics/stocks-report/products",
                operation="analytics_stocks_products",
                request_context=self._request_context(),
                call=lambda: self._transport.sdk.analytics.get_stocks_products(
                    current_period,
                    "",
                    False,
                    {"field": "openCardCount", "mode": "desc"},
                    [],
                    offset,
                    nm_ids=nm_ids,
                    limit=limit,
                ),
            )
        except WBTransportError as exc:
            raise WBAnalyticsError(**exc.__dict__) from exc
        return {"data": resp.data, "total": resp.total}

    async def create_warehouse_remains_task(self, date_from: str | None = None) -> str:
        try:
            result = await self._transport.call(
                endpoint="/api/v1/analytics/warehouse-remains/tasks",
                operation="analytics_warehouse_task_create",
                request_context=self._request_context(),
                call=lambda: self._transport.sdk.analytics.create_warehouse_remains_task(
                    {"dateFrom": date_from}
                ),
            )
        except WBTransportError as exc:
            raise WBAnalyticsError(**exc.__dict__) from exc
        if isinstance(result, dict):
            return str(result.get("taskId") or result.get("task_id") or result.get("id"))
        return str(result)

    async def get_warehouse_remains_task_status(self, task_id: str) -> str:
        try:
            result = await self._transport.call(
                endpoint="/api/v1/analytics/warehouse-remains/tasks/status",
                operation="analytics_warehouse_task_status",
                request_context=self._request_context(),
                call=lambda: self._transport.sdk.analytics.get_warehouse_remains_task_status(
                    int(task_id)
                ),
            )
        except WBTransportError as exc:
            raise WBAnalyticsError(**exc.__dict__) from exc
        if isinstance(result, dict):
            return result.get("status", "error")
        return str(result)

    async def get_warehouse_remains_task_download(self, task_id: str) -> bytes:
        try:
            return await self._transport.call(
                endpoint="/api/v1/analytics/warehouse-remains/tasks/download",
                operation="analytics_warehouse_task_download",
                request_context=self._request_context(),
                call=lambda: self._transport.sdk.analytics.get_warehouse_remains_task_download(
                    int(task_id)
                ),
            )
        except WBTransportError as exc:
            raise WBAnalyticsError(**exc.__dict__) from exc
