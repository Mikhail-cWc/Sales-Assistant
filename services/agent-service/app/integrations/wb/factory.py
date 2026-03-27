import logging
from dataclasses import dataclass

from ...config import WBIntegrationConfig
from .cache import CacheStore, InMemoryCacheStore, RedisCacheStore, SingleFlight
from .context import WBUserContext, get_current_wb_user_context
from .providers import (
    ProdAnalyticsProvider,
    ProdContentProvider,
    ProdNewsProvider,
    SyntheticAnalyticsProvider,
    SyntheticContentProvider,
    SyntheticNewsProvider,
)
from typing import Literal

WBDomain = Literal["news", "analytics", "content"]
from .services import ProductSearchService, WBAnalyticsService, WBContentService, WBNewsService
from .transport import WBTransport

logger = logging.getLogger(__name__)


class MissingWBUserContextError(RuntimeError):
    pass


@dataclass
class WBServiceBundle:
    news_service: object
    analytics_service: WBAnalyticsService
    content_service: object
    product_search_service: ProductSearchService


class WBServiceFactory:
    def __init__(self, config: WBIntegrationConfig) -> None:
        self._config = config
        self._cache: CacheStore = self._build_cache()
        self._single_flight = SingleFlight()
        self._transports: dict[tuple[str, str], WBTransport] = {}
        self._bundles: dict[str, WBServiceBundle] = {}

    def for_current_user(self) -> WBServiceBundle:
        context = get_current_wb_user_context()
        if context is None or not context.user_id:
            raise MissingWBUserContextError("WB tools require a non-empty user_id")
        return self.for_user(context)

    def for_user(self, user_context: WBUserContext) -> WBServiceBundle:
        bundle = self._bundles.get(user_context.cache_scope)
        if bundle is not None:
            return bundle

        news_service = WBNewsService(
            provider=self._build_news_provider(user_context),
            cache=self._cache,
            single_flight=self._single_flight,
            user_context=user_context,
            ttl_seconds=self._config.cache_ttl.news_seconds,
        )
        analytics_service = WBAnalyticsService(
            client=self._build_analytics_provider(user_context),
            cache=self._cache,
            single_flight=self._single_flight,
            user_context=user_context,
            analytics_ttl_seconds=self._config.cache_ttl.analytics_seconds,
            capability_ttl_seconds=self._config.cache_ttl.capability_seconds,
            task_status_ttl_seconds=self._config.cache_ttl.task_status_seconds,
        )
        content_service = WBContentService(
            provider=self._build_content_provider(user_context),
            cache=self._cache,
            single_flight=self._single_flight,
            user_context=user_context,
            ttl_seconds=self._config.cache_ttl.catalog_seconds,
        )
        product_search_service = ProductSearchService(
            catalog_loader=content_service,
            user_context=user_context,
        )
        bundle = WBServiceBundle(
            news_service=news_service,
            analytics_service=analytics_service,
            content_service=content_service,
            product_search_service=product_search_service,
        )
        self._bundles[user_context.cache_scope] = bundle
        return bundle

    async def aclose(self) -> None:
        for transport in self._transports.values():
            await transport.aclose()
        await self._cache.aclose()

    def _build_cache(self) -> CacheStore:
        if self._config.cache_backend == "memory":
            return InMemoryCacheStore()
        return RedisCacheStore(self._config.redis.url)

    def _build_news_provider(self, user_context: WBUserContext):
        if self._config.source_mode == "synthetic":
            return SyntheticNewsProvider()
        return ProdNewsProvider(self._transport_for(user_context, "news"), user_context)

    def _build_analytics_provider(self, user_context: WBUserContext):
        if self._config.source_mode == "synthetic":
            return SyntheticAnalyticsProvider()
        return ProdAnalyticsProvider(self._transport_for(user_context, "analytics"), user_context)

    def _build_content_provider(self, user_context: WBUserContext):
        if self._config.source_mode == "synthetic":
            return SyntheticContentProvider()
        return ProdContentProvider(self._transport_for(user_context, "content"), user_context)

    def _transport_for(self, user_context: WBUserContext, domain: WBDomain) -> WBTransport:
        key = (domain, user_context.token_fingerprint)
        transport = self._transports.get(key)
        if transport is not None:
            return transport

        logger.info(
            "WB transport created",
            extra={
                "user_id": user_context.user_id,
                "token_fingerprint": user_context.token_fingerprint,
                "wb_domain": domain,
            },
        )
        transport = WBTransport(
            api_token=user_context.api_token,
            timeout_seconds=self._config.timeout_seconds,
            max_retries=self._config.max_retries,
            retry_base_delay_seconds=self._config.retry_base_delay_seconds,
            retry_max_delay_seconds=self._config.retry_max_delay_seconds,
        )
        self._transports[key] = transport
        return transport
