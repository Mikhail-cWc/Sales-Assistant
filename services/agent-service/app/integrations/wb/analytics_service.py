from typing import Any

from .analytics_cache import TTLCache
from .cache import SingleFlight
from .context import WBUserContext
from .services.analytics import CAPABILITY_SEARCH_KEY
from .services.analytics import WBAnalyticsService as _WBAnalyticsService


class _AsyncTTLCacheAdapter:
    def __init__(self, cache: TTLCache) -> None:
        self._cache = cache

    async def get(self, key: str) -> Any | None:
        return self._cache.get(key)

    async def set(self, key: str, value: Any, ttl_seconds: float) -> None:
        self._cache.set(key, value, ttl_seconds)

    async def invalidate(self, key: str) -> None:
        self._cache.invalidate(key)

    async def aclose(self) -> None:
        return None


class WBAnalyticsService(_WBAnalyticsService):
    def __init__(
        self,
        client,
        cache: TTLCache,
        sleep_func=None,
    ) -> None:
        super().__init__(
            client=client,
            cache=_AsyncTTLCacheAdapter(cache),
            single_flight=SingleFlight(),
            user_context=WBUserContext(
                user_id="test-user",
                session_id="test-session",
                api_token="test-token",
                token_fingerprint="test-token",
            ),
            analytics_ttl_seconds=300,
            capability_ttl_seconds=3600,
            task_status_ttl_seconds=300,
            sleep_func=sleep_func,
        )

    def _capability_cache_key(self, name: str) -> str:
        return name


__all__ = ["CAPABILITY_SEARCH_KEY", "WBAnalyticsService"]
