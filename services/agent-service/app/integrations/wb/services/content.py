import logging
from typing import Any

from ..cache import CacheStore, SingleFlight
from ..context import WBUserContext
from ..providers.base import ContentProvider

logger = logging.getLogger(__name__)


class WBContentService:
    def __init__(
        self,
        provider: ContentProvider,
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

    async def load_all_cards(self, limit: int = 100) -> list[dict[str, Any]]:
        cache_key = f"{self._user_context.cache_scope}:catalog"
        cached = await self._cache.get(cache_key)
        if cached is not None:
            logger.info(
                "WB service cache hit",
                extra={
                    **self._request_context(),
                    "wb_domain": "content",
                    "wb_operation": "content_cards_list",
                    "wb_source": self._provider.source,
                    "cache_hit": True,
                },
            )
            return cached

        async def _producer() -> list[dict[str, Any]]:
            all_cards = await self._provider.load_all_cards(limit=limit)
            await self._cache.set(cache_key, all_cards, self._ttl_seconds)
            logger.info(
                "WB service cache miss",
                extra={
                    **self._request_context(),
                    "wb_domain": "content",
                    "wb_operation": "content_cards_list",
                    "wb_source": self._provider.source,
                    "cache_hit": False,
                    "cards_count": len(all_cards),
                },
            )
            return all_cards

        return await self._single_flight.do(cache_key, _producer)

    def _request_context(self) -> dict[str, Any]:
        return {
            "user_id": self._user_context.user_id,
            "session_id": self._user_context.session_id,
            "token_fingerprint": self._user_context.token_fingerprint,
        }
