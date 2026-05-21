import asyncio
import csv
import hashlib
import io
import json
import logging
import time
from collections.abc import Awaitable, Callable
from datetime import date, datetime, timedelta
from typing import Any, Protocol
from zoneinfo import ZoneInfo

from ..cache import CacheStore, SingleFlight
from ..context import WBUserContext
from ..errors import WBAnalyticsError

logger = logging.getLogger(__name__)

MSK_TZ = ZoneInfo("Europe/Moscow")

CAPABILITY_SEARCH_KEY = "search_jam"

POLL_INTERVAL_SECONDS = 2.0
POLL_TIMEOUT_SECONDS = 120.0


def _msk_now() -> datetime:
    return datetime.now(tz=MSK_TZ)


def default_selected_period() -> dict[str, str]:
    today = _msk_now().date()
    end = today - timedelta(days=1)
    start = end - timedelta(days=6)
    return {"start": start.isoformat(), "end": end.isoformat()}


def default_past_period(selected: dict[str, str]) -> dict[str, str]:
    end = date.fromisoformat(selected["start"]) - timedelta(days=1)
    start = end - timedelta(days=6)
    return {"start": start.isoformat(), "end": end.isoformat()}


def today_msk() -> str:
    return _msk_now().date().isoformat()


def parse_csv_bytes(data: bytes) -> list[dict[str, str]]:
    reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig")))
    return list(reader)

class AnalyticsClient(Protocol):
    @property
    def source(self) -> str:
        ...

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
        ...

    async def get_sales_funnel_products_history(
        self,
        selected_period: dict[str, str],
        nm_ids: list[int],
        aggregation_level: str = "day",
    ) -> dict[str, Any]:
        ...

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
        ...

    async def get_search_report_product_search_texts(
        self,
        nm_id: int,
        current_period: dict[str, str],
        limit: int = 20,
        offset: int = 0,
    ) -> dict[str, Any]:
        ...

    async def get_search_report_product_orders(
        self,
        nm_id: int,
        search_texts: list[str],
        current_period: dict[str, str],
        limit: int = 20,
        offset: int = 0,
    ) -> dict[str, Any]:
        ...

    async def get_stocks_products(
        self,
        current_period: dict[str, str],
        nm_ids: list[int] | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> dict[str, Any]:
        ...

    async def create_warehouse_remains_task(self, date_from: str | None = None) -> str:
        ...

    async def get_warehouse_remains_task_status(self, task_id: str) -> str:
        ...

    async def get_warehouse_remains_task_download(self, task_id: str) -> bytes:
        ...


class WBAnalyticsService:
    def __init__(
        self,
        client: AnalyticsClient,
        cache: CacheStore,
        single_flight: SingleFlight,
        user_context: WBUserContext,
        analytics_ttl_seconds: int,
        capability_ttl_seconds: int,
        task_status_ttl_seconds: int,
        sleep_func: Callable[[float], Awaitable[None]] | None = None,
    ) -> None:
        self._client = client
        self._cache = cache
        self._single_flight = single_flight
        self._user_context = user_context
        self._analytics_ttl_seconds = analytics_ttl_seconds
        self._capability_ttl_seconds = capability_ttl_seconds
        self._task_status_ttl_seconds = task_status_ttl_seconds
        self._sleep = sleep_func or asyncio.sleep
        self._poll_timeout: float = POLL_TIMEOUT_SECONDS

    def _source(self) -> str | None:
        return getattr(self._client, "source", None)

    def _make_envelope(
        self,
        action: str,
        status: str,
        data: Any,
        summary: str,
        *,
        warnings: list[str] | None = None,
        errors: list[dict] | None = None,
        period: dict | None = None,
        sources: list[str] | None = None,
        sdk_methods: list[str] | None = None,
        capabilities: dict | None = None,
        cache_hit: bool = False,
    ) -> dict[str, Any]:
        return {
            "status": status,
            "action": action,
            "summary": summary,
            "data": data,
            "warnings": warnings or [],
            "errors": errors or [],
            "meta": {
                "period": period,
                "cache_hit": cache_hit,
                "capabilities": capabilities or {},
                "sources": sources or [],
                "sdk_methods_used": sdk_methods or [],
                "cache_key_scope": self._user_context.cache_scope,
            },
        }

    def _validation_error(self, action: str, message: str) -> dict[str, Any]:
        return self._make_envelope(
            action,
            "validation_error",
            None,
            message,
            errors=[{"code": "validation_error", "message": message}],
            capabilities={"jam_search": True},
        )

    def _capability_cache_key(self, name: str) -> str:
        return f"{self._user_context.cache_scope}:capability:{name}"

    async def _is_search_unavailable(self) -> bool:
        return await self._cache.get(self._capability_cache_key(CAPABILITY_SEARCH_KEY)) is not None

    async def _mark_search_unavailable(self) -> None:
        await self._cache.set(
            self._capability_cache_key(CAPABILITY_SEARCH_KEY),
            False,
            self._capability_ttl_seconds,
        )

    def _data_cache_key(self, action: str, **params: Any) -> str:
        normalized = json.dumps(params, sort_keys=True, ensure_ascii=False, default=str)
        digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:16]
        return f"{self._user_context.cache_scope}:analytics:{action}:{digest}"

    async def _cached_call(
        self,
        action: str,
        cache_params: dict[str, Any],
        loader: Callable[[], Awaitable[dict[str, Any]]],
    ) -> tuple[dict[str, Any], bool]:
        cache_key = self._data_cache_key(action, **cache_params)
        cached = await self._cache.get(cache_key)
        if cached is not None:
            logger.info(
                "WB analytics cache hit",
                extra={
                    "user_id": self._user_context.user_id,
                    "token_fingerprint": self._user_context.token_fingerprint,
                    "wb_domain": "analytics",
                    "wb_operation": action,
                    "wb_source": self._source(),
                    "cache_hit": True,
                },
            )
            return cached, True

        async def _producer() -> dict[str, Any]:
            result = await loader()
            await self._cache.set(cache_key, result, self._analytics_ttl_seconds)
            logger.info(
                "WB analytics cache miss",
                extra={
                    "user_id": self._user_context.user_id,
                    "token_fingerprint": self._user_context.token_fingerprint,
                    "wb_domain": "analytics",
                    "wb_operation": action,
                    "wb_source": self._source(),
                    "cache_hit": False,
                },
            )
            return result

        return await self._single_flight.do(cache_key, _producer), False

    async def funnel_overview(
        self,
        selected_period: dict[str, str] | None = None,
        past_period: dict[str, str] | None = None,
        nm_ids: list[int] | None = None,
        brand_names: list[str] | None = None,
        subject_ids: list[int] | None = None,
        tag_ids: list[int] | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> dict[str, Any]:
        sel = selected_period or default_selected_period()
        past = past_period or default_past_period(sel)
        try:
            result, cache_hit = await self._cached_call(
                "funnel_overview",
                {
                    "selected_period": sel,
                    "past_period": past,
                    "nm_ids": nm_ids,
                    "brand_names": brand_names,
                    "subject_ids": subject_ids,
                    "tag_ids": tag_ids,
                    "limit": limit,
                    "offset": offset,
                },
                lambda: self._client.get_sales_funnel_products(
                    selected_period=sel,
                    past_period=past,
                    nm_ids=nm_ids,
                    brand_names=brand_names,
                    subject_ids=subject_ids,
                    tag_ids=tag_ids,
                    limit=limit,
                    offset=offset,
                ),
            )
            count = result.get("total") or len(result.get("data") or [])
            return self._make_envelope(
                "funnel_overview",
                "ok",
                result,
                f"Воронка по {count} товарам.",
                period={"selected": sel, "past": past},
                sources=["analytics"],
                sdk_methods=["analytics.get_sales_funnel_products"],
                capabilities={"jam_search": True},
                cache_hit=cache_hit,
            )
        except WBAnalyticsError as e:
            return self._make_envelope(
                "funnel_overview",
                "upstream_error",
                None,
                f"Ошибка API: {e.message}",
                errors=[{"code": "upstream_error", "message": e.message, "status_code": e.status_code}],
                capabilities={"jam_search": True},
            )

    async def funnel_history(
        self,
        nm_ids: list[int],
        selected_period: dict[str, str] | None = None,
        aggregation_level: str = "day",
    ) -> dict[str, Any]:
        if not nm_ids or len(nm_ids) > 20:
            return self._validation_error("funnel_history", "nm_ids must contain 1..20 items")
        sel = selected_period or default_selected_period()
        try:
            result, cache_hit = await self._cached_call(
                "funnel_history",
                {
                    "selected_period": sel,
                    "nm_ids": nm_ids,
                    "aggregation_level": aggregation_level,
                },
                lambda: self._client.get_sales_funnel_products_history(
                    selected_period=sel,
                    nm_ids=nm_ids,
                    aggregation_level=aggregation_level,
                ),
            )
            return self._make_envelope(
                "funnel_history",
                "ok",
                result,
                f"История воронки для {len(nm_ids)} товаров.",
                period={"selected": sel},
                sources=["analytics"],
                sdk_methods=["analytics.get_sales_funnel_products_history"],
                capabilities={"jam_search": True},
                cache_hit=cache_hit,
            )
        except WBAnalyticsError as e:
            return self._make_envelope(
                "funnel_history",
                "upstream_error",
                None,
                f"Ошибка API: {e.message}",
                errors=[{"code": "upstream_error", "message": e.message}],
                capabilities={"jam_search": True},
            )

    async def stock_snapshot(
        self,
        nm_ids: list[int] | None = None,
        date_from: str | None = None,
    ) -> dict[str, Any]:
        sdk_methods: list[str] = []
        warnings: list[str] = []
        rows = await self._poll_warehouse_remains(date_from=date_from, sdk_methods=sdk_methods)
        if rows is not None:
            return self._make_envelope(
                "stock_snapshot",
                "ok",
                {"rows": rows},
                f"Остатки по {len(rows)} позициям (warehouse_remains).",
                sources=["warehouse_remains"],
                sdk_methods=sdk_methods,
                capabilities={"jam_search": True},
            )

        warnings.append("warehouse_remains task недоступен")

        try:
            current_day = date_from or today_msk()
            period = {"start": current_day, "end": current_day}
            result, cache_hit = await self._cached_call(
                "stock_snapshot_fallback",
                {"period": period, "nm_ids": nm_ids},
                lambda: self._client.get_stocks_products(current_period=period, nm_ids=nm_ids),
            )
            sdk_methods.append("analytics.get_stocks_products")
            return self._make_envelope(
                "stock_snapshot",
                "ok",
                result,
                "Остатки из stocks-report (fallback).",
                warnings=warnings,
                sources=["stocks_products"],
                sdk_methods=sdk_methods,
                capabilities={"jam_search": True},
                cache_hit=cache_hit,
            )
        except WBAnalyticsError as e:
            warnings.append(f"get_stocks_products failed: {e.message}")

        return self._make_envelope(
            "stock_snapshot",
            "partial",
            None,
            "Все источники остатков недоступны.",
            warnings=warnings,
            errors=[{"code": "all_fallbacks_failed", "message": "No stock data available"}],
            sdk_methods=sdk_methods,
            capabilities={"jam_search": True},
        )

    async def _poll_warehouse_remains(
        self,
        date_from: str | None,
        sdk_methods: list[str],
    ) -> list[dict] | None:
        create_key = self._data_cache_key("warehouse_task", date_from=date_from)
        task_id = await self._cache.get(create_key)
        if task_id is None:
            try:
                task_id = await self._client.create_warehouse_remains_task(date_from=date_from)
                await self._cache.set(create_key, task_id, self._task_status_ttl_seconds)
                sdk_methods.append("analytics.create_warehouse_remains_task")
            except WBAnalyticsError:
                return None

        deadline = time.monotonic() + self._poll_timeout
        while time.monotonic() < deadline:
            try:
                await self._sleep(POLL_INTERVAL_SECONDS)
            except Exception:
                return None
            try:
                status = await self._client.get_warehouse_remains_task_status(task_id)
                sdk_methods.append("analytics.get_warehouse_remains_task_status")
            except WBAnalyticsError:
                return None
            if status == "done":
                download_key = self._data_cache_key("warehouse_download", task_id=task_id)
                cached_rows = await self._cache.get(download_key)
                if cached_rows is not None:
                    return cached_rows
                try:
                    csv_bytes = await self._client.get_warehouse_remains_task_download(task_id)
                    sdk_methods.append("analytics.get_warehouse_remains_task_download")
                    rows = parse_csv_bytes(csv_bytes)
                    await self._cache.set(download_key, rows, self._analytics_ttl_seconds)
                    return rows
                except WBAnalyticsError:
                    return None
            if status == "error":
                return None
        return None

    async def search_overview(
        self,
        current_period: dict[str, str] | None = None,
        past_period: dict[str, str] | None = None,
        nm_ids: list[int] | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> dict[str, Any]:
        if await self._is_search_unavailable():
            return self._make_envelope(
                "search_overview",
                "capability_unavailable",
                None,
                "Поисковая аналитика (Jam) недоступна для вашего тарифа.",
                capabilities={"jam_search": False},
            )
        sel = current_period or default_selected_period()
        past = past_period or default_past_period(sel)
        try:
            result, cache_hit = await self._cached_call(
                "search_overview",
                {
                    "current_period": sel,
                    "past_period": past,
                    "nm_ids": nm_ids,
                    "limit": limit,
                    "offset": offset,
                },
                lambda: self._client.get_search_report(
                    current_period=sel,
                    past_period=past,
                    nm_ids=nm_ids,
                    limit=limit,
                    offset=offset,
                ),
            )
            return self._make_envelope(
                "search_overview",
                "ok",
                result,
                "Поисковый отчёт получен.",
                period={"current": sel, "past": past},
                sources=["analytics_search"],
                sdk_methods=["analytics.get_search_report"],
                capabilities={"jam_search": True},
                cache_hit=cache_hit,
            )
        except WBAnalyticsError as e:
            if e.is_capability_error:
                await self._mark_search_unavailable()
                return self._make_envelope(
                    "search_overview",
                    "capability_unavailable",
                    None,
                    "Поисковая аналитика (Jam) недоступна. Требуется подписка.",
                    capabilities={"jam_search": False},
                )
            return self._make_envelope(
                "search_overview",
                "upstream_error",
                None,
                f"Ошибка API: {e.message}",
                errors=[{"code": "upstream_error", "message": e.message}],
                capabilities={"jam_search": True},
            )

    async def search_texts(
        self,
        nm_id: int,
        current_period: dict[str, str] | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> dict[str, Any]:
        if await self._is_search_unavailable():
            return self._make_envelope(
                "search_texts",
                "capability_unavailable",
                None,
                "Поисковая аналитика (Jam) недоступна.",
                capabilities={"jam_search": False},
            )
        sel = current_period or default_selected_period()
        try:
            result, cache_hit = await self._cached_call(
                "search_texts",
                {
                    "nm_id": nm_id,
                    "current_period": sel,
                    "limit": limit,
                    "offset": offset,
                },
                lambda: self._client.get_search_report_product_search_texts(
                    nm_id=nm_id,
                    current_period=sel,
                    limit=limit,
                    offset=offset,
                ),
            )
            return self._make_envelope(
                "search_texts",
                "ok",
                result,
                f"Поисковые запросы для товара {nm_id}.",
                period={"current": sel},
                sources=["analytics_search"],
                sdk_methods=["analytics.get_search_report_product_search_texts"],
                capabilities={"jam_search": True},
                cache_hit=cache_hit,
            )
        except WBAnalyticsError as e:
            if e.is_capability_error:
                await self._mark_search_unavailable()
                return self._make_envelope(
                    "search_texts",
                    "capability_unavailable",
                    None,
                    "Jam недоступен.",
                    capabilities={"jam_search": False},
                )
            return self._make_envelope(
                "search_texts",
                "upstream_error",
                None,
                f"Ошибка: {e.message}",
                errors=[{"code": "upstream_error", "message": e.message}],
                capabilities={"jam_search": True},
            )

    async def search_orders(
        self,
        nm_id: int,
        search_texts: list[str],
        current_period: dict[str, str] | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> dict[str, Any]:
        if not search_texts or len(search_texts) > 30:
            return self._validation_error("search_orders", "search_texts must contain 1..30 items")
        sel = current_period or default_selected_period()
        try:
            start_d = date.fromisoformat(sel["start"])
            end_d = date.fromisoformat(sel["end"])
            if (end_d - start_d).days >= 7:
                return self._validation_error("search_orders", "Period must not exceed 7 days")
        except (KeyError, ValueError):
            return self._validation_error("search_orders", "Invalid period format")

        if await self._is_search_unavailable():
            return self._make_envelope(
                "search_orders",
                "capability_unavailable",
                None,
                "Jam недоступен.",
                capabilities={"jam_search": False},
            )
        try:
            result, cache_hit = await self._cached_call(
                "search_orders",
                {
                    "nm_id": nm_id,
                    "search_texts": search_texts,
                    "current_period": sel,
                    "limit": limit,
                    "offset": offset,
                },
                lambda: self._client.get_search_report_product_orders(
                    nm_id=nm_id,
                    search_texts=search_texts,
                    current_period=sel,
                    limit=limit,
                    offset=offset,
                ),
            )
            return self._make_envelope(
                "search_orders",
                "ok",
                result,
                f"Заказы по {len(search_texts)} запросам для товара {nm_id}.",
                period={"current": sel},
                sources=["analytics_search"],
                sdk_methods=["analytics.get_search_report_product_orders"],
                capabilities={"jam_search": True},
                cache_hit=cache_hit,
            )
        except WBAnalyticsError as e:
            if e.is_capability_error:
                await self._mark_search_unavailable()
                return self._make_envelope(
                    "search_orders",
                    "capability_unavailable",
                    None,
                    "Jam недоступен.",
                    capabilities={"jam_search": False},
                )
            return self._make_envelope(
                "search_orders",
                "upstream_error",
                None,
                f"Ошибка: {e.message}",
                errors=[{"code": "upstream_error", "message": e.message}],
                capabilities={"jam_search": True},
            )

    async def product_diagnose(
        self,
        nm_id: int,
        selected_period: dict[str, str] | None = None,
        include_search: bool = True,
    ) -> dict[str, Any]:
        sdk_methods: list[str] = []
        warnings: list[str] = []
        errors: list[dict] = []
        sel = selected_period or default_selected_period()

        funnel = None
        try:
            funnel = await self._client.get_sales_funnel_products(selected_period=sel, nm_ids=[nm_id])
            sdk_methods.append("analytics.get_sales_funnel_products")
        except WBAnalyticsError as e:
            errors.append({"source": "funnel", "message": e.message})

        stock = await self._poll_warehouse_remains(date_from=None, sdk_methods=sdk_methods)
        if stock is None:
            try:
                current_day = today_msk()
                stock = await self._client.get_stocks_products(
                    current_period={"start": current_day, "end": current_day},
                    nm_ids=[nm_id],
                )
                sdk_methods.append("analytics.get_stocks_products")
                warnings.append("warehouse_remains недоступен, использован stocks_products")
            except WBAnalyticsError as e:
                warnings.append(f"Данные остатков недоступны: {e.message}")

        search = None
        if include_search:
            if await self._is_search_unavailable():
                warnings.append("Jam/поиск недоступен (кэш), search пропущен")
            else:
                try:
                    search = await self._client.get_search_report(current_period=sel, nm_ids=[nm_id])
                    sdk_methods.append("analytics.get_search_report")
                except WBAnalyticsError as e:
                    if e.is_capability_error:
                        await self._mark_search_unavailable()
                        warnings.append("Jam/поиск недоступен для вашего тарифа")
                    else:
                        warnings.append(f"Поисковые данные недоступны: {e.message}")

        status = "ok" if not errors else ("partial" if funnel or stock else "upstream_error")
        sources = list(
            {
                s
                for s in [
                    "analytics" if funnel else None,
                    "warehouse_remains" if stock and "analytics.create_warehouse_remains_task" in sdk_methods else None,
                    "stocks_products" if "analytics.get_stocks_products" in sdk_methods else None,
                    "analytics_search" if search else None,
                ]
                if s
            }
        )
        return self._make_envelope(
            "product_diagnose",
            status,
            {"funnel": funnel, "stock": stock, "search": search},
            f"Диагностика товара {nm_id}: funnel={'есть' if funnel else 'нет'}, "
            f"stock={'есть' if stock else 'нет'}, search={'есть' if search else 'нет'}.",
            warnings=warnings,
            errors=errors,
            period={"selected": sel},
            sources=sources,
            sdk_methods=sdk_methods,
            capabilities={"jam_search": not await self._is_search_unavailable()},
        )

    async def product_events_calendar(
        self,
        nm_id: int,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> dict[str, Any]:
        if self._source() != "synthetic":
            return self._make_envelope(
                "product_events_calendar",
                "capability_unavailable",
                None,
                "История изменений карточки доступна только в демо-режиме.",
                errors=[{
                    "code": "capability_unavailable",
                    "message": "История изменений карточки доступна только в демо-режиме.",
                }],
            )

        result = await self._client.get_product_events_calendar(  # type: ignore[attr-defined]
            nm_id=nm_id,
            start_date=start_date,
            end_date=end_date,
        )
        period = result.get("period", {})
        return self._make_envelope(
            "product_events_calendar",
            "ok",
            result,
            f"Найдено {result['total_events']} событий для товара {nm_id}.",
            period=period,
            sources=["synthetic"],
            sdk_methods=["synthetic.product_events_calendar"],
            capabilities={},
        )
