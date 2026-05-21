import json
import logging
from typing import Annotated, Optional

from langchain_core.tools import tool

from ...integrations.wb import (
    MissingWBUserContextError,
    WBServiceFactory,
    get_current_wb_user_context,
)
from .session_cache import (
    SessionToolCache,
    current_session_cache_scope,
    is_session_cacheable_result,
    with_session_cache_meta,
)

logger = logging.getLogger(__name__)


def create_search_overview_tool(
    factory: WBServiceFactory,
    *,
    session_tool_cache: SessionToolCache,
    ttl_seconds: int,
):
    @tool
    async def search_overview(
        current_period: Annotated[
            Optional[dict],
            'Период: {"start": "YYYY-MM-DD", "end": "YYYY-MM-DD"}. По умолчанию: последние 7 дней по МСК.',
        ] = None,
        past_period: Annotated[
            Optional[dict],
            "Период сравнения (тот же формат). По умолчанию: 7 дней перед current_period.",
        ] = None,
        nm_ids: Annotated[
            Optional[list[int]],
            "Фильтр по артикулам WB (nmId). Оставь None для всех карточек.",
        ] = None,
        limit: Annotated[int, "Количество карточек в ответе (по умолчанию 50)."] = 50,
        offset: Annotated[int, "Смещение пагинации (по умолчанию 0)."] = 0,
    ) -> str:
        """
        Поисковый отчёт по карточкам продавца: видимость в поиске WB, показы, частота по запросам.
        Требует Jam-подписку. Используй для вопроса «насколько мои товары видны в поиске WB».
        Для топ-запросов конкретного товара — используй search_texts.
        status=capability_unavailable → Jam недоступен, честно сообщи пользователю.
        """
        user_context = get_current_wb_user_context()
        cache_scope = current_session_cache_scope(user_context)
        cache_args = {
            "current_period": current_period,
            "past_period": past_period,
            "nm_ids": nm_ids,
            "limit": limit,
            "offset": offset,
        }
        if cache_scope is not None:
            session_id, user_id = cache_scope
            cached = await session_tool_cache.get(
                session_id=session_id,
                user_id=user_id,
                tool_name="search_overview",
                tool_args=cache_args,
            )
            if cached is not None:
                return json.dumps(with_session_cache_meta(cached, hit=True), ensure_ascii=False)

        try:
            service = factory.for_current_user().analytics_service
            result = await service.search_overview(
                current_period=current_period,
                past_period=past_period,
                nm_ids=nm_ids,
                limit=limit,
                offset=offset,
            )
            if cache_scope is not None and is_session_cacheable_result(result):
                session_id, user_id = cache_scope
                await session_tool_cache.set(
                    session_id=session_id,
                    user_id=user_id,
                    tool_name="search_overview",
                    tool_args=cache_args,
                    value=result,
                    ttl_seconds=ttl_seconds,
                )
            return json.dumps(with_session_cache_meta(result, hit=False), ensure_ascii=False)
        except MissingWBUserContextError as exc:
            return _missing_context_error("search_overview", exc)
        except Exception as exc:
            logger.exception("search_overview tool error")
            return _internal_error("search_overview", exc)

    return search_overview


def create_search_texts_tool(
    factory: WBServiceFactory,
    *,
    session_tool_cache: SessionToolCache,
    ttl_seconds: int,
):
    @tool
    async def search_texts(
        nm_id: Annotated[int, "Артикул WB (nmId) одного товара."],
        current_period: Annotated[
            Optional[dict],
            'Период: {"start": "YYYY-MM-DD", "end": "YYYY-MM-DD"}. По умолчанию: последние 7 дней по МСК.',
        ] = None,
        limit: Annotated[int, "Количество запросов в ответе (по умолчанию 20)."] = 20,
        offset: Annotated[int, "Смещение пагинации (по умолчанию 0)."] = 0,
    ) -> str:
        """
        Топ поисковых запросов, по которым конкретный товар появляется в выдаче WB.
        Требует Jam-подписку. Используй для SEO-анализа карточки: «по каким запросам меня находят».
        Типичный сценарий: получить топ-запросы здесь → передать их в search_orders для анализа конверсии.
        status=capability_unavailable → Jam недоступен, честно сообщи пользователю.
        """
        user_context = get_current_wb_user_context()
        cache_scope = current_session_cache_scope(user_context)
        cache_args = {
            "nm_id": nm_id,
            "current_period": current_period,
            "limit": limit,
            "offset": offset,
        }
        if cache_scope is not None:
            session_id, user_id = cache_scope
            cached = await session_tool_cache.get(
                session_id=session_id,
                user_id=user_id,
                tool_name="search_texts",
                tool_args=cache_args,
            )
            if cached is not None:
                return json.dumps(with_session_cache_meta(cached, hit=True), ensure_ascii=False)

        try:
            service = factory.for_current_user().analytics_service
            result = await service.search_texts(
                nm_id=nm_id,
                current_period=current_period,
                limit=limit,
                offset=offset,
            )
            if cache_scope is not None and is_session_cacheable_result(result):
                session_id, user_id = cache_scope
                await session_tool_cache.set(
                    session_id=session_id,
                    user_id=user_id,
                    tool_name="search_texts",
                    tool_args=cache_args,
                    value=result,
                    ttl_seconds=ttl_seconds,
                )
            return json.dumps(with_session_cache_meta(result, hit=False), ensure_ascii=False)
        except MissingWBUserContextError as exc:
            return _missing_context_error("search_texts", exc)
        except Exception as exc:
            logger.exception("search_texts tool error")
            return _internal_error("search_texts", exc)

    return search_texts


def create_search_orders_tool(
    factory: WBServiceFactory,
    *,
    session_tool_cache: SessionToolCache,
    ttl_seconds: int,
):
    @tool
    async def search_orders(
        nm_id: Annotated[int, "Артикул WB (nmId) одного товара."],
        search_texts: Annotated[
            list[str],
            "Поисковые запросы для анализа (1–30 штук). Возьми из результата search_texts.",
        ],
        current_period: Annotated[
            Optional[dict],
            'Период: {"start": "YYYY-MM-DD", "end": "YYYY-MM-DD"}. Обязателен, не более 7 дней.',
        ] = None,
        limit: Annotated[int, "Количество записей в ответе (по умолчанию 20)."] = 20,
        offset: Annotated[int, "Смещение пагинации (по умолчанию 0)."] = 0,
    ) -> str:
        """
        Количество заказов по конкретным поисковым запросам для одного товара за период ≤7 дней.
        Требует Jam-подписку. Используй ПОСЛЕ search_texts: взять топ-запросы оттуда и передать сюда.
        Отвечает на вопрос «какие из моих поисковых запросов реально конвертируются в заказы».
        status=capability_unavailable → Jam недоступен, честно сообщи пользователю.
        """
        user_context = get_current_wb_user_context()
        cache_scope = current_session_cache_scope(user_context)
        cache_args = {
            "nm_id": nm_id,
            "search_texts": search_texts,
            "current_period": current_period,
            "limit": limit,
            "offset": offset,
        }
        if cache_scope is not None:
            session_id, user_id = cache_scope
            cached = await session_tool_cache.get(
                session_id=session_id,
                user_id=user_id,
                tool_name="search_orders",
                tool_args=cache_args,
            )
            if cached is not None:
                return json.dumps(with_session_cache_meta(cached, hit=True), ensure_ascii=False)

        try:
            service = factory.for_current_user().analytics_service
            result = await service.search_orders(
                nm_id=nm_id,
                search_texts=search_texts,
                current_period=current_period,
                limit=limit,
                offset=offset,
            )
            if cache_scope is not None and is_session_cacheable_result(result):
                session_id, user_id = cache_scope
                await session_tool_cache.set(
                    session_id=session_id,
                    user_id=user_id,
                    tool_name="search_orders",
                    tool_args=cache_args,
                    value=result,
                    ttl_seconds=ttl_seconds,
                )
            return json.dumps(with_session_cache_meta(result, hit=False), ensure_ascii=False)
        except MissingWBUserContextError as exc:
            return _missing_context_error("search_orders", exc)
        except Exception as exc:
            logger.exception("search_orders tool error")
            return _internal_error("search_orders", exc)

    return search_orders


def _missing_context_error(action: str, exc: Exception) -> str:
    return json.dumps(
        {
            "status": "validation_error",
            "action": action,
            "summary": str(exc),
            "data": None,
            "warnings": [],
            "errors": [{"code": "missing_user_context", "message": str(exc)}],
            "meta": {"cache_hit": False, "session_cache_hit": False, "capabilities": {}},
        },
        ensure_ascii=False,
    )


def _internal_error(action: str, exc: Exception) -> str:
    return json.dumps(
        {
            "status": "upstream_error",
            "action": action,
            "summary": f"Внутренняя ошибка: {exc}",
            "data": None,
            "warnings": [],
            "errors": [{"code": "internal_error", "message": str(exc)}],
            "meta": {"cache_hit": False, "session_cache_hit": False},
        },
        ensure_ascii=False,
    )
