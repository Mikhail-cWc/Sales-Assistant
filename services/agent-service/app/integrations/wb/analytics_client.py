import asyncio
import csv
import io
import random
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Awaitable, Callable
from zoneinfo import ZoneInfo

from wbsdk import AsyncWBClient
from wbsdk.exceptions import WBAPIError, WBAuthError, WBNotFoundError, WBRateLimitError

MSK_TZ = ZoneInfo("Europe/Moscow")


def _msk_now() -> datetime:
    return datetime.now(tz=MSK_TZ)


def default_selected_period() -> dict[str, str]:
    """Последние 7 полных дней по МСК (вчера включительно)."""
    today = _msk_now().date()
    end = today - timedelta(days=1)
    start = end - timedelta(days=6)
    return {"start": start.isoformat(), "end": end.isoformat()}


def default_past_period(selected: dict[str, str]) -> dict[str, str]:
    """7 дней перед selected_period."""
    from datetime import date
    end = date.fromisoformat(selected["start"]) - timedelta(days=1)
    start = end - timedelta(days=6)
    return {"start": start.isoformat(), "end": end.isoformat()}


def today_msk() -> str:
    return _msk_now().date().isoformat()


def parse_csv_bytes(data: bytes) -> list[dict[str, str]]:
    reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig")))
    return list(reader)


@dataclass
class WBAnalyticsError(Exception):
    message: str
    status_code: int | None = None
    endpoint: str | None = None
    is_capability_error: bool = False

    @property
    def retriable(self) -> bool:
        return self.status_code == 429 or (
            self.status_code is not None and self.status_code >= 500
        )


class WBAnalyticsClient:
    """Тонкая обёртка вокруг wbsdk.AsyncWBClient для analytics API."""

    def __init__(
        self,
        analytics_api_token: str,
        timeout_seconds: int = 30,
        max_retries: int = 3,
        retry_base_delay_seconds: float = 1.0,
        retry_max_delay_seconds: float = 30.0,
        sleep_func: Callable[[float], Awaitable[None]] | None = None,
    ) -> None:
        self._sdk = AsyncWBClient(
            token=analytics_api_token,
            timeout=float(timeout_seconds),
            retry_attempts=1,  # Retry управляем сами
        )
        self._max_retries = max_retries
        self._base_delay = retry_base_delay_seconds
        self._max_delay = retry_max_delay_seconds
        self._sleep = sleep_func or asyncio.sleep

    async def aclose(self) -> None:
        await self._sdk.close()

    # --- Funnel ---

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
        async def _call():
            return await self._sdk.analytics.get_sales_funnel_products(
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
        resp = await self._call_with_retry("get_sales_funnel_products", _call)
        return {"data": resp.data, "total": resp.total, "cursor": resp.cursor}

    async def get_sales_funnel_products_history(
        self,
        selected_period: dict[str, str],
        nm_ids: list[int],
        aggregation_level: str = "day",
    ) -> dict[str, Any]:
        async def _call():
            return await self._sdk.analytics.get_sales_funnel_products_history(
                selected_period, nm_ids, aggregation_level=aggregation_level
            )
        resp = await self._call_with_retry("get_sales_funnel_products_history", _call)
        return {"data": resp.data}

    # --- Search (Jam-gated) ---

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
        async def _call():
            return await self._sdk.analytics.get_search_report(
                current_period, _order_by, limit, offset,
                past_period=past_period,
                nm_ids=nm_ids,
                subject_ids=subject_ids,
                brand_names=brand_names,
                tag_ids=tag_ids,
            )
        resp = await self._call_with_retry(
            "get_search_report", _call, jam_gated=True
        )
        return {"data": resp.data, "total": resp.total}

    async def get_search_report_product_search_texts(
        self,
        nm_id: int,
        current_period: dict[str, str],
        limit: int = 20,
        offset: int = 0,
    ) -> dict[str, Any]:
        payload = {
            "nmID": nm_id,
            "period": current_period,
            "limit": limit,
            "offset": offset,
        }
        async def _call():
            return await self._sdk.analytics.get_search_report_product_search_texts(
                payload
            )
        resp = await self._call_with_retry(
            "get_search_report_product_search_texts", _call, jam_gated=True
        )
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
        async def _call():
            return await self._sdk.analytics.get_search_report_product_orders(payload)
        resp = await self._call_with_retry(
            "get_search_report_product_orders", _call, jam_gated=True
        )
        return {"data": resp.data}

    # --- Stocks ---

    async def get_stocks_products(
        self,
        current_period: dict[str, str],
        nm_ids: list[int] | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> dict[str, Any]:
        async def _call():
            return await self._sdk.analytics.get_stocks_products(
                current_period,
                "",          # stock_type: all
                False,       # skip_deleted_nm
                {"field": "openCardCount", "mode": "desc"},  # order_by default
                [],          # availability_filters: all
                offset,
                nm_ids=nm_ids,
                limit=limit,
            )
        resp = await self._call_with_retry("get_stocks_products", _call)
        return {"data": resp.data, "total": resp.total}

    async def create_warehouse_remains_task(
        self, date_from: str | None = None
    ) -> str:
        """Returns task_id as string."""
        _date_from = date_from or today_msk()
        async def _call():
            return await self._sdk.analytics.create_warehouse_remains_task(
                {"dateFrom": _date_from}
            )
        result = await self._call_with_retry("create_warehouse_remains_task", _call)
        # result может быть dict с task_id или int напрямую
        if isinstance(result, dict):
            task_id = result.get("taskId") or result.get("task_id") or result.get("id")
        else:
            task_id = result
        return str(task_id)

    async def get_warehouse_remains_task_status(self, task_id: str) -> str:
        """Returns status: 'new' | 'processing' | 'done' | 'error'."""
        async def _call():
            return await self._sdk.analytics.get_warehouse_remains_task_status(
                int(task_id)
            )
        result = await self._call_with_retry(
            "get_warehouse_remains_task_status", _call
        )
        if isinstance(result, dict):
            return result.get("status", "error")
        return str(result)

    async def get_warehouse_remains_task_download(self, task_id: str) -> bytes:
        async def _call():
            return await self._sdk.analytics.get_warehouse_remains_task_download(
                int(task_id)
            )
        return await self._call_with_retry(
            "get_warehouse_remains_task_download", _call
        )

    # --- Internal ---

    async def _call_with_retry(
        self,
        endpoint: str,
        call: Callable[[], Awaitable[Any]],
        *,
        jam_gated: bool = False,
    ) -> Any:
        last_exc: Exception | None = None
        for attempt in range(self._max_retries):
            try:
                return await call()
            except WBAPIError as exc:
                analytics_exc = self._normalize_exc(exc, endpoint, jam_gated=jam_gated)
                if not analytics_exc.retriable or attempt == self._max_retries - 1:
                    raise analytics_exc
                delay = min(
                    self._base_delay * (2 ** attempt) * (1 + random.random() * 0.1),
                    self._max_delay,
                )
                last_exc = analytics_exc
                await self._sleep(delay)
        raise last_exc  # type: ignore

    def _normalize_exc(
        self,
        exc: WBAPIError,
        endpoint: str,
        *,
        jam_gated: bool,
    ) -> WBAnalyticsError:
        is_cap = jam_gated and isinstance(exc, (WBAuthError, WBNotFoundError))
        return WBAnalyticsError(
            message=str(exc),
            status_code=exc.status_code,
            endpoint=endpoint,
            is_capability_error=is_cap,
        )
