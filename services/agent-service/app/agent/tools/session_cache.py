import copy
import hashlib
import json
from typing import Any

from ...integrations.wb.cache import CacheStore, InMemoryCacheStore
from ...integrations.wb.context import WBUserContext


# Процесс-локальный TTL-кэш для повторного использования инструмента в течение одного пользовательского сеанса
class SessionToolCache:
    def __init__(self, store: CacheStore | None = None) -> None:
        self._store = store or InMemoryCacheStore()

    async def get(
        self,
        *,
        session_id: str,
        user_id: str,
        tool_name: str,
        tool_args: dict[str, Any],
    ) -> Any | None:
        if not session_id or not user_id:
            return None
        return await self._store.get(self._key(session_id, user_id, tool_name, tool_args))

    async def set(
        self,
        *,
        session_id: str,
        user_id: str,
        tool_name: str,
        tool_args: dict[str, Any],
        value: Any,
        ttl_seconds: float,
    ) -> None:
        if not session_id or not user_id or ttl_seconds <= 0:
            return
        await self._store.set(
            self._key(session_id, user_id, tool_name, tool_args),
            value,
            ttl_seconds,
        )

    async def aclose(self) -> None:
        await self._store.aclose()

    @staticmethod
    def _key(
        session_id: str,
        user_id: str,
        tool_name: str,
        tool_args: dict[str, Any],
    ) -> str:
        normalized_args = json.dumps(tool_args, sort_keys=True, ensure_ascii=False, default=str)
        digest = hashlib.sha256(normalized_args.encode("utf-8")).hexdigest()[:16]
        return f"tool_session:{session_id}:{user_id}:{tool_name}:{digest}"


def is_session_cacheable_result(result: dict[str, Any]) -> bool:
    status = result.get("status")
    if status in {"validation_error", "upstream_error"}:
        return False
    errors = result.get("errors")
    return not isinstance(errors, list) or len(errors) == 0


def with_session_cache_meta(result: dict[str, Any], *, hit: bool) -> dict[str, Any]:
    payload = copy.deepcopy(result)
    meta = dict(payload.get("meta") or {})
    meta["session_cache_hit"] = hit
    payload["meta"] = meta
    return payload


def current_session_cache_scope(user_context: WBUserContext | None) -> tuple[str, str] | None:
    if user_context is None or not user_context.user_id or not user_context.session_id:
        return None
    return user_context.session_id, user_context.user_id
