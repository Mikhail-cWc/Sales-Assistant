import json
from typing import Annotated, Literal

from langchain_core.tools import tool

from .session_cache import (
    SessionToolCache,
    current_session_cache_scope,
    is_session_cacheable_result,
    with_session_cache_meta,
)
from ...integrations.wb import MissingWBUserContextError, WBServiceFactory, get_current_wb_user_context


def create_product_search_tool(
    factory: WBServiceFactory,
    *,
    session_tool_cache: SessionToolCache,
    ttl_seconds: int,
):

    @tool
    async def product_search(
        query: Annotated[
            str,
            (
                "Что искать в карточках текущего продавца: название или часть названия карточки, "
                "nmId WB, артикул продавца (vendorCode), бренд или предмет."
            ),
        ],
        mode: Annotated[
            Literal["auto", "nm_id", "vendor_code", "text"],
            (
                "Режим поиска по карточкам продавца: auto определяет тип запроса сам, "
                "nm_id ищет только по nmId, vendor_code только по артикулу продавца, "
                "text ищет по тексту карточки (название, бренд, предмет)."
            ),
        ] = "auto",
        limit: Annotated[int, "Максимум карточек продавца в ответе"] = 10,
    ) -> str:
        """
        Поиск ПО КАРТОЧКАМ ТОВАРОВ текущего продавца в его каталоге Wildberries.
        Это не поиск по всему маркетплейсу и не поиск чужих товаров.

        Используй, когда нужно:
        - найти карточку продавца по названию, части названия, бренду, предмету или vendorCode;
        - показать пользователю, какие его карточки подходят под запрос;
        - сопоставить текстовое название или vendorCode с точным nmId;
        - получить nmId ПЕРЕД вызовом analytics, если пользователь не назвал его явно.

        Не используй, если nmId уже известен и нужны метрики/остатки/аналитика: тогда сразу вызывай analytics.

        Возвращает JSON со статусом, выбранным режимом поиска, результатами и метаданными.
        """
        user_context = get_current_wb_user_context()
        cache_scope = current_session_cache_scope(user_context)
        cache_args = {"query": query, "mode": mode, "limit": limit}
        if cache_scope is not None:
            session_id, user_id = cache_scope
            cached = await session_tool_cache.get(
                session_id=session_id,
                user_id=user_id,
                tool_name="product_search",
                tool_args=cache_args,
            )
            if cached is not None:
                return json.dumps(with_session_cache_meta(cached, hit=True), ensure_ascii=False)

        try:
            search_service = factory.for_current_user().product_search_service
        except MissingWBUserContextError as exc:
            return json.dumps(
                with_session_cache_meta({
                    "status": "validation_error",
                    "query": query,
                    "mode_requested": mode,
                    "mode_resolved": None,
                    "results": [],
                    "message": str(exc),
                    "meta": {
                        "cache_hit": False,
                        "capabilities": {},
                    },
                }, hit=False),
                ensure_ascii=False,
            )

        result = await search_service.search(query=query, mode=mode, limit=limit)
        if cache_scope is not None and is_session_cacheable_result(result):
            session_id, user_id = cache_scope
            await session_tool_cache.set(
                session_id=session_id,
                user_id=user_id,
                tool_name="product_search",
                tool_args=cache_args,
                value=result,
                ttl_seconds=ttl_seconds,
            )
        return json.dumps(with_session_cache_meta(result, hit=False), ensure_ascii=False)

    return product_search


__all__ = ["create_product_search_tool"]
