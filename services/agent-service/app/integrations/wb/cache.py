import asyncio
import copy
import json
import time
from collections.abc import Awaitable, Callable
from typing import Any, Protocol

try:
    from redis.asyncio import Redis
except ModuleNotFoundError:  # pragma: no cover - exercised when dependency is absent locally
    Redis = None  # type: ignore[assignment]


class CacheStore(Protocol):
    async def get(self, key: str) -> Any | None: ...

    async def set(self, key: str, value: Any, ttl_seconds: float) -> None: ...

    async def invalidate(self, key: str) -> None: ...

    async def aclose(self) -> None: ...


class InMemoryCacheStore:

    def __init__(self) -> None:
        self._store: dict[str, tuple[Any, float]] = {}

    async def get(self, key: str) -> Any | None:
        entry = self._store.get(key)
        if entry is None:
            return None
        value, expires_at = entry
        if time.monotonic() > expires_at:
            self._store.pop(key, None)
            return None
        return copy.deepcopy(value)

    async def set(self, key: str, value: Any, ttl_seconds: float) -> None:
        self._store[key] = (copy.deepcopy(value), time.monotonic() + ttl_seconds)

    async def invalidate(self, key: str) -> None:
        self._store.pop(key, None)

    async def aclose(self) -> None:
        return None


class RedisCacheStore:

    def __init__(self, redis_url: str) -> None:
        if Redis is None:
            raise RuntimeError("redis package is required for RedisCacheStore")
        self._client = Redis.from_url(redis_url, encoding="utf-8", decode_responses=True)

    async def get(self, key: str) -> Any | None:
        raw_value = await self._client.get(key)
        if raw_value is None:
            return None
        return json.loads(raw_value)

    async def set(self, key: str, value: Any, ttl_seconds: float) -> None:
        await self._client.set(
            key, json.dumps(value, ensure_ascii=False), ex=max(1, int(ttl_seconds))
        )

    async def invalidate(self, key: str) -> None:
        await self._client.delete(key)

    async def aclose(self) -> None:
        await self._client.aclose()


# Дедупликации параллельных одинаковых запросов внутри одного процесса.
class SingleFlight:

    def __init__(self) -> None:
        self._lock = asyncio.Lock()
        self._futures: dict[str, asyncio.Future[Any]] = {}

    async def do(self, key: str, producer: Callable[[], Awaitable[Any]]) -> Any:
        async with self._lock:
            existing = self._futures.get(key)
            if existing is None:
                loop = asyncio.get_running_loop()
                existing = loop.create_future()
                existing.add_done_callback(_consume_future_exception)
                self._futures[key] = existing
                should_produce = True
            else:
                should_produce = False

        if not should_produce:
            return await existing

        try:
            result = await producer()
        except Exception as exc:
            existing.set_exception(exc)
            raise
        else:
            existing.set_result(result)
            return result
        finally:
            async with self._lock:
                self._futures.pop(key, None)


def _consume_future_exception(future: asyncio.Future[Any]) -> None:
    if future.cancelled():
        return
    try:
        future.exception()
    except Exception:
        return
