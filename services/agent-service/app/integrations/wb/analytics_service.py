import asyncio
import logging
import time
from typing import Any

from .analytics_cache import TTLCache
from .analytics_client import (
    WBAnalyticsClient,
    WBAnalyticsError,
    default_past_period,
    default_selected_period,
    parse_csv_bytes,
    today_msk,
)

logger = logging.getLogger(__name__)

CAPABILITY_SEARCH_KEY = "capability:search_jam"
CAPABILITY_TTL_SECONDS = 21_600.0  # 6 hours

POLL_INTERVAL_SECONDS = 2.0
POLL_TIMEOUT_SECONDS = 30.0


class WBAnalyticsService:
    def __init__(
        self,
        client: WBAnalyticsClient,
        cache: TTLCache,
        sleep_func=None,
    ) -> None:
        self._client = client
        self._cache = cache
        self._sleep = sleep_func or asyncio.sleep
        self._poll_timeout: float = POLL_TIMEOUT_SECONDS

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
            },
        }

    def _validation_error(self, action: str, message: str) -> dict[str, Any]:
        return self._make_envelope(
            action, "validation_error", None, message,
            errors=[{"code": "validation_error", "message": message}],
        )

    def _is_search_unavailable(self) -> bool:
        return self._cache.get(CAPABILITY_SEARCH_KEY) is not None

    def _mark_search_unavailable(self) -> None:
        self._cache.set(CAPABILITY_SEARCH_KEY, False, CAPABILITY_TTL_SECONDS)

    # --- Public actions ---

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
            result = await self._client.get_sales_funnel_products(
                selected_period=sel,
                past_period=past,
                nm_ids=nm_ids,
                brand_names=brand_names,
                subject_ids=subject_ids,
                tag_ids=tag_ids,
                limit=limit,
                offset=offset,
            )
            count = result.get("total") or len(result.get("data") or [])
            return self._make_envelope(
                "funnel_overview", "ok", result,
                f"Воронка по {count} товарам.",
                period={"selected": sel, "past": past},
                sources=["analytics"],
                sdk_methods=["analytics.get_sales_funnel_products"],
            )
        except WBAnalyticsError as e:
            return self._make_envelope(
                "funnel_overview", "upstream_error", None,
                f"Ошибка API: {e.message}",
                errors=[{"code": "upstream_error", "message": e.message, "status_code": e.status_code}],
            )

    async def funnel_history(
        self,
        nm_ids: list[int],
        selected_period: dict[str, str] | None = None,
        aggregation_level: str = "day",
    ) -> dict[str, Any]:
        if not nm_ids or len(nm_ids) > 20:
            return self._validation_error(
                "funnel_history", "nm_ids must contain 1..20 items"
            )
        sel = selected_period or default_selected_period()
        try:
            result = await self._client.get_sales_funnel_products_history(
                selected_period=sel, nm_ids=nm_ids, aggregation_level=aggregation_level
            )
            return self._make_envelope(
                "funnel_history", "ok", result,
                f"История воронки для {len(nm_ids)} товаров.",
                period={"selected": sel},
                sources=["analytics"],
                sdk_methods=["analytics.get_sales_funnel_products_history"],
            )
        except WBAnalyticsError as e:
            return self._make_envelope(
                "funnel_history", "upstream_error", None,
                f"Ошибка API: {e.message}",
                errors=[{"code": "upstream_error", "message": e.message}],
            )

    async def stock_snapshot(
        self,
        nm_ids: list[int] | None = None,
        date_from: str | None = None,
    ) -> dict[str, Any]:
        sdk_methods: list[str] = []
        warnings: list[str] = []

        # Step 1: warehouse_remains
        rows = await self._poll_warehouse_remains(
            date_from=date_from, sdk_methods=sdk_methods
        )
        if rows is not None:
            return self._make_envelope(
                "stock_snapshot", "ok", {"rows": rows},
                f"Остатки по {len(rows)} позициям (warehouse_remains).",
                sources=["warehouse_remains"],
                sdk_methods=sdk_methods,
            )

        warnings.append("warehouse_remains task недоступен")

        # Step 2: fallback → get_stocks_products
        try:
            _date = date_from or today_msk()
            period = {"start": _date, "end": _date}
            result = await self._client.get_stocks_products(
                current_period=period, nm_ids=nm_ids
            )
            sdk_methods.append("analytics.get_stocks_products")
            return self._make_envelope(
                "stock_snapshot", "ok", result,
                "Остатки из stocks-report (fallback).",
                warnings=warnings,
                sources=["stocks_products"],
                sdk_methods=sdk_methods,
            )
        except WBAnalyticsError as e:
            warnings.append(f"get_stocks_products failed: {e.message}")

        return self._make_envelope(
            "stock_snapshot", "partial", None,
            "Все источники остатков недоступны.",
            warnings=warnings,
            errors=[{"code": "all_fallbacks_failed", "message": "No stock data available"}],
            sdk_methods=sdk_methods,
        )

    async def _poll_warehouse_remains(
        self,
        date_from: str | None,
        sdk_methods: list[str],
    ) -> list[dict] | None:
        """Returns parsed CSV rows or None on failure/timeout."""
        try:
            task_id = await self._client.create_warehouse_remains_task(date_from=date_from)
            sdk_methods.append("analytics.create_warehouse_remains_task")
        except WBAnalyticsError:
            return None

        deadline = time.monotonic() + self._poll_timeout
        while time.monotonic() < deadline:
            try:
                await self._sleep(POLL_INTERVAL_SECONDS)
            except Exception:
                return None  # sleep interrupted (e.g. in tests) — treat as timeout
            try:
                status = await self._client.get_warehouse_remains_task_status(task_id)
                sdk_methods.append("analytics.get_warehouse_remains_task_status")
            except WBAnalyticsError:
                return None
            if status == "done":
                try:
                    csv_bytes = await self._client.get_warehouse_remains_task_download(task_id)
                    sdk_methods.append("analytics.get_warehouse_remains_task_download")
                    return parse_csv_bytes(csv_bytes)
                except WBAnalyticsError:
                    return None
            if status == "error":
                return None
        return None  # timeout

    async def search_overview(
        self,
        current_period: dict[str, str] | None = None,
        past_period: dict[str, str] | None = None,
        nm_ids: list[int] | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> dict[str, Any]:
        if self._is_search_unavailable():
            return self._make_envelope(
                "search_overview", "capability_unavailable", None,
                "Поисковая аналитика (Jam) недоступна для вашего тарифа.",
                capabilities={"jam_search": False},
            )
        sel = current_period or default_selected_period()
        past = past_period or default_past_period(sel)
        try:
            result = await self._client.get_search_report(
                current_period=sel, past_period=past, nm_ids=nm_ids,
                limit=limit, offset=offset,
            )
            return self._make_envelope(
                "search_overview", "ok", result,
                "Поисковый отчёт получен.",
                period={"current": sel, "past": past},
                sources=["analytics_search"],
                sdk_methods=["analytics.get_search_report"],
                capabilities={"jam_search": True},
            )
        except WBAnalyticsError as e:
            if e.is_capability_error:
                self._mark_search_unavailable()
                return self._make_envelope(
                    "search_overview", "capability_unavailable", None,
                    "Поисковая аналитика (Jam) недоступна. Требуется подписка.",
                    capabilities={"jam_search": False},
                )
            return self._make_envelope(
                "search_overview", "upstream_error", None,
                f"Ошибка API: {e.message}",
                errors=[{"code": "upstream_error", "message": e.message}],
            )

    async def search_texts(
        self,
        nm_id: int,
        current_period: dict[str, str] | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> dict[str, Any]:
        if self._is_search_unavailable():
            return self._make_envelope(
                "search_texts", "capability_unavailable", None,
                "Поисковая аналитика (Jam) недоступна.",
                capabilities={"jam_search": False},
            )
        sel = current_period or default_selected_period()
        try:
            result = await self._client.get_search_report_product_search_texts(
                nm_id=nm_id, current_period=sel, limit=limit, offset=offset,
            )
            return self._make_envelope(
                "search_texts", "ok", result,
                f"Поисковые запросы для товара {nm_id}.",
                period={"current": sel},
                sources=["analytics_search"],
                sdk_methods=["analytics.get_search_report_product_search_texts"],
            )
        except WBAnalyticsError as e:
            if e.is_capability_error:
                self._mark_search_unavailable()
                return self._make_envelope(
                    "search_texts", "capability_unavailable", None,
                    "Jam недоступен.",
                    capabilities={"jam_search": False},
                )
            return self._make_envelope(
                "search_texts", "upstream_error", None, f"Ошибка: {e.message}",
                errors=[{"code": "upstream_error", "message": e.message}],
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
            return self._validation_error(
                "search_orders", "search_texts must contain 1..30 items"
            )
        sel = current_period or default_selected_period()
        # Validate period max 7 days
        from datetime import date
        try:
            start_d = date.fromisoformat(sel["start"])
            end_d = date.fromisoformat(sel["end"])
            if (end_d - start_d).days >= 7:
                return self._validation_error(
                    "search_orders", "Period must not exceed 7 days"
                )
        except (KeyError, ValueError):
            return self._validation_error("search_orders", "Invalid period format")

        if self._is_search_unavailable():
            return self._make_envelope(
                "search_orders", "capability_unavailable", None,
                "Jam недоступен.",
                capabilities={"jam_search": False},
            )
        try:
            result = await self._client.get_search_report_product_orders(
                nm_id=nm_id, search_texts=search_texts, current_period=sel,
                limit=limit, offset=offset,
            )
            return self._make_envelope(
                "search_orders", "ok", result,
                f"Заказы по {len(search_texts)} запросам для товара {nm_id}.",
                period={"current": sel},
                sources=["analytics_search"],
                sdk_methods=["analytics.get_search_report_product_orders"],
            )
        except WBAnalyticsError as e:
            if e.is_capability_error:
                self._mark_search_unavailable()
                return self._make_envelope(
                    "search_orders", "capability_unavailable", None, "Jam недоступен.",
                    capabilities={"jam_search": False},
                )
            return self._make_envelope(
                "search_orders", "upstream_error", None, f"Ошибка: {e.message}",
                errors=[{"code": "upstream_error", "message": e.message}],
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

        # 1. Funnel (required)
        funnel = None
        try:
            funnel = await self._client.get_sales_funnel_products(
                selected_period=sel, nm_ids=[nm_id]
            )
            sdk_methods.append("analytics.get_sales_funnel_products")
        except WBAnalyticsError as e:
            errors.append({"source": "funnel", "message": e.message})

        # 2. Stock (warehouse_remains → stocks_products fallback)
        stock = await self._poll_warehouse_remains(
            date_from=None, sdk_methods=sdk_methods
        )
        if stock is None:
            try:
                _date = today_msk()
                stock = await self._client.get_stocks_products(
                    current_period={"start": _date, "end": _date}, nm_ids=[nm_id]
                )
                sdk_methods.append("analytics.get_stocks_products")
                warnings.append("warehouse_remains недоступен, использован stocks_products")
            except WBAnalyticsError as e:
                warnings.append(f"Данные остатков недоступны: {e.message}")

        # 3. Search (optional, Jam-gated)
        search = None
        if include_search:
            if self._is_search_unavailable():
                warnings.append("Jam/поиск недоступен (кэш), search пропущен")
            else:
                try:
                    search = await self._client.get_search_report(
                        current_period=sel, nm_ids=[nm_id]
                    )
                    sdk_methods.append("analytics.get_search_report")
                except WBAnalyticsError as e:
                    if e.is_capability_error:
                        self._mark_search_unavailable()
                        warnings.append("Jam/поиск недоступен для вашего тарифа")
                    else:
                        warnings.append(f"Поисковые данные недоступны: {e.message}")

        status = "ok" if not errors else ("partial" if funnel or stock else "upstream_error")
        sources = list({
            s for s in [
                "analytics" if funnel else None,
                "warehouse_remains" if stock and "analytics.create_warehouse_remains_task" in sdk_methods else None,
                "stocks_products" if "analytics.get_stocks_products" in sdk_methods else None,
                "analytics_search" if search else None,
            ]
            if s
        })
        return self._make_envelope(
            "product_diagnose", status,
            {"funnel": funnel, "stock": stock, "search": search},
            f"Диагностика товара {nm_id}: funnel={'есть' if funnel else 'нет'}, "
            f"stock={'есть' if stock else 'нет'}, search={'есть' if search else 'нет'}.",
            warnings=warnings,
            errors=errors,
            period={"selected": sel},
            sources=sources,
            sdk_methods=sdk_methods,
        )
