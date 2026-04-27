import json
import logging
from datetime import date, datetime, timezone
from typing import Annotated

from langchain_core.tools import tool

from ...integrations.wb import (
    MissingWBUserContextError,
    WBServiceFactory,
    WBTransportError,
    build_news_error_response,
    get_current_wb_user_context,
)
from .session_cache import (
    SessionToolCache,
    current_session_cache_scope,
    is_session_cacheable_result,
    with_session_cache_meta,
)

logger = logging.getLogger(__name__)


def create_wb_news_tool(
    factory: WBServiceFactory,
    *,
    session_tool_cache: SessionToolCache,
    ttl_seconds: int,
):
    @tool
    async def wb_news(
        from_date: Annotated[
            str, "Дата начала периода в формате YYYY-MM-DD. Обязательный параметр."
        ],
        to_date: Annotated[
            str | None,
            "Дата конца периода в формате YYYY-MM-DD. Необязательный параметр, фильтруется локально.",
        ] = None,
    ) -> str:
        """
        Возвращает новости кабинета продавца WB за период и визитку продавца.
        """
        validation_error = _validate_range(from_date, to_date)
        if validation_error is not None:
            return json.dumps(
                with_session_cache_meta(validation_error, hit=False), ensure_ascii=False
            )

        try:
            logger.info("WB news tool request")
            user_context = get_current_wb_user_context()
            cache_scope = current_session_cache_scope(user_context)
            cache_args = {"from_date": from_date, "to_date": to_date}
            if cache_scope is not None:
                session_id, user_id = cache_scope
                cached = await session_tool_cache.get(
                    session_id=session_id,
                    user_id=user_id,
                    tool_name="wb_news",
                    tool_args=cache_args,
                )
                if cached is not None:
                    return json.dumps(with_session_cache_meta(cached, hit=True), ensure_ascii=False)

            bundle = factory.for_current_user()
            result = await bundle.news_service.fetch_seller_news(
                from_date=from_date, to_date=to_date
            )
            if "meta" not in result:
                result["meta"] = {
                    "cache_hit": False,
                    "capabilities": {"seller_news": True},
                    "cache_key_scope": get_current_wb_user_context().cache_scope,
                }
            result["summary"] = _build_summary(result)
            if cache_scope is not None and is_session_cacheable_result(result):
                session_id, user_id = cache_scope
                await session_tool_cache.set(
                    session_id=session_id,
                    user_id=user_id,
                    tool_name="wb_news",
                    tool_args=cache_args,
                    value=result,
                    ttl_seconds=ttl_seconds,
                )
            return json.dumps(with_session_cache_meta(result, hit=False), ensure_ascii=False)
        except MissingWBUserContextError as exc:
            checked_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
            return json.dumps(
                with_session_cache_meta(
                    {
                        "connectivity": {"ok": False, "checked_at": checked_at},
                        "seller": None,
                        "news": {"data": []},
                        "limits": {},
                        "errors": [{"code": "missing_user_context", "message": str(exc)}],
                        "summary": str(exc),
                        "meta": {
                            "cache_hit": False,
                            "capabilities": {},
                        },
                    },
                    hit=False,
                ),
                ensure_ascii=False,
            )
        except WBTransportError as exc:
            logger.warning(
                "WB API error in tool",
                extra={
                    "endpoint": exc.endpoint,
                    "status_code": exc.status_code,
                    "retry_after_seconds": exc.retry_after_seconds,
                    "limits": exc.limits,
                },
            )
            user_context = get_current_wb_user_context()
            if user_context is None:
                raise
            error_response = build_news_error_response(user_context, exc)
            return json.dumps(
                with_session_cache_meta(error_response, hit=False), ensure_ascii=False
            )
        except Exception as exc:  # pragma: no cover - defensive path
            logger.exception("Unexpected WB tool error")
            checked_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
            return json.dumps(
                with_session_cache_meta(
                    {
                        "connectivity": {"ok": False, "checked_at": checked_at},
                        "seller": None,
                        "news": {"data": []},
                        "limits": {},
                        "errors": [
                            {
                                "code": "internal_error",
                                "message": str(exc),
                            }
                        ],
                        "summary": "WB API temporarily unavailable due to internal error.",
                    },
                    hit=False,
                ),
                ensure_ascii=False,
            )

    return wb_news


def _build_summary(result: dict) -> str:
    seller = result.get("seller") or {}
    seller_name = seller.get("name") or "unknown seller"
    news_count = len((result.get("news") or {}).get("data") or [])
    return f"WB connectivity ok; seller={seller_name}; news_count={news_count}."


def _validate_range(from_date: str, to_date: str | None) -> dict | None:
    try:
        start = date.fromisoformat(from_date)
    except (TypeError, ValueError):
        return _validation_error_envelope("from_date must be a valid date in YYYY-MM-DD format")

    if to_date is None:
        return None

    try:
        end = date.fromisoformat(to_date)
    except ValueError:
        return _validation_error_envelope("to_date must be a valid date in YYYY-MM-DD format")

    if end < start:
        return _validation_error_envelope("to_date must be greater than or equal to from_date")

    return None


def _validation_error_envelope(message: str) -> dict:
    checked_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    return {
        "status": "validation_error",
        "connectivity": {"ok": False, "checked_at": checked_at},
        "seller": None,
        "news": {"data": []},
        "limits": {},
        "errors": [{"code": "validation_error", "message": message}],
        "summary": message,
        "meta": {
            "cache_hit": False,
            "capabilities": {},
        },
    }
