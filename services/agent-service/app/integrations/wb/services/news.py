import logging
from datetime import date, datetime, timezone
from typing import Any

from ..cache import CacheStore, SingleFlight
from ..context import WBUserContext
from ..providers.base import NewsProvider
from ..transport import WBTransportError

logger = logging.getLogger(__name__)


class WBNewsService:
    def __init__(
        self,
        provider: NewsProvider,
        cache: CacheStore,
        single_flight: SingleFlight,
        user_context: WBUserContext,
        ttl_seconds: int,
    ) -> None:
        self._provider = provider
        self._cache = cache
        self._single_flight = single_flight
        self._user_context = user_context
        self._ttl_seconds = ttl_seconds

    async def fetch_seller_news(
        self,
        from_date: str,
        to_date: str | None = None,
    ) -> dict[str, Any]:
        cache_key = f"{self._user_context.cache_scope}:news:seller_news:{from_date}:{to_date or ''}"
        cached = await self._cache.get(cache_key)
        if cached is not None:
            logger.info(
                "WB service cache hit",
                extra={
                    **self._request_context(),
                    "wb_domain": "news",
                    "wb_operation": "seller_news",
                    "wb_source": self._provider.source,
                    "cache_hit": True,
                },
            )
            return self._with_meta(cached, cache_hit=True)

        async def _producer() -> dict[str, Any]:
            payload = await self._provider.fetch_seller_news_data(from_date)
            payload = self._filter_to_date(payload, to_date)
            await self._cache.set(cache_key, payload, self._ttl_seconds)
            logger.info(
                "WB service cache miss",
                extra={
                    **self._request_context(),
                    "wb_domain": "news",
                    "wb_operation": "seller_news",
                    "wb_source": self._provider.source,
                    "cache_hit": False,
                },
            )
            return payload

        result = await self._single_flight.do(cache_key, _producer)
        return self._with_meta(result, cache_hit=False)

    def _request_context(self) -> dict[str, Any]:
        return {
            "user_id": self._user_context.user_id,
            "session_id": self._user_context.session_id,
            "token_fingerprint": self._user_context.token_fingerprint,
        }

    def _with_meta(self, payload: dict[str, Any], *, cache_hit: bool) -> dict[str, Any]:
        result = dict(payload)
        result["meta"] = {
            "cache_hit": cache_hit,
            "capabilities": result.get("capabilities", {"seller_news": True}),
            "cache_key_scope": self._user_context.cache_scope,
        }
        return result

    def _filter_to_date(self, payload: dict[str, Any], to_date: str | None) -> dict[str, Any]:
        if to_date is None:
            return payload

        end_date = date.fromisoformat(to_date)
        result = dict(payload)
        news = dict(result.get("news") or {})
        filtered: list[dict[str, Any]] = []
        for item in news.get("data") or []:
            item_date = self._news_item_date(item)
            if item_date is None or item_date <= end_date:
                filtered.append(item)
        news["data"] = filtered
        result["news"] = news
        return result

    def _news_item_date(self, item: dict[str, Any]) -> date | None:
        raw_value = item.get("date")
        if raw_value is None:
            return None
        try:
            return date.fromisoformat(str(raw_value)[:10])
        except ValueError:
            return None


def build_news_error_response(
    user_context: WBUserContext,
    exc: WBTransportError,
) -> dict[str, Any]:
    checked_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    code = _map_error_code(exc.status_code)
    return {
        "connectivity": {"ok": False, "checked_at": checked_at},
        "seller": None,
        "news": {"data": []},
        "limits": exc.limits or {},
        "errors": [
            {
                "code": code,
                "status_code": exc.status_code,
                "endpoint": exc.endpoint,
                "message": exc.message,
                "retry_after_seconds": exc.retry_after_seconds,
            }
        ],
        "summary": f"WB API request failed with {code}.",
        "meta": {
            "cache_hit": False,
            "capabilities": {"seller_news": not exc.is_capability_error},
            "cache_key_scope": user_context.cache_scope,
        },
    }


def _map_error_code(status_code: int | None) -> str:
    if status_code == 400:
        return "bad_request"
    if status_code == 401:
        return "unauthorized"
    if status_code == 403:
        return "access_denied"
    if status_code == 429:
        return "rate_limited"
    if status_code and status_code >= 500:
        return "server_error"
    return "request_error"
