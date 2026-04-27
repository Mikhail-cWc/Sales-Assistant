import asyncio
import logging
import random
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from wbsdk import AsyncWBClient
from wbsdk.config import BASE_URLS
from wbsdk.exceptions import WBAPIError, WBAuthError, WBNotFoundError

logger = logging.getLogger(__name__)


@dataclass
class WBTransportError(Exception):
    message: str
    status_code: int | None = None
    endpoint: str | None = None
    retry_after_seconds: int | None = None
    limits: dict[str, Any] | None = None
    capability_name: str | None = None
    is_capability_error: bool = False

    def __post_init__(self) -> None:
        super().__init__(self.message)

    def __str__(self) -> str:
        return self.message

    @property
    def retriable(self) -> bool:
        return self.status_code == 429 or (self.status_code is not None and self.status_code >= 500)


class WBTransport:
    def __init__(
        self,
        api_token: str,
        timeout_seconds: int = 30,
        max_retries: int = 3,
        retry_base_delay_seconds: float = 1.0,
        retry_max_delay_seconds: float = 30.0,
        base_urls: dict[str, str] | None = None,
        sleep_func: Callable[[float], Awaitable[None]] | None = None,
    ) -> None:
        self._sdk = AsyncWBClient(
            token=api_token,
            timeout=float(timeout_seconds),
            retry_attempts=1,
            base_urls=base_urls or BASE_URLS.copy(),
        )
        self._max_retries = max(1, max_retries)
        self._base_delay = retry_base_delay_seconds
        self._max_delay = retry_max_delay_seconds
        self._sleep = sleep_func or asyncio.sleep

    async def aclose(self) -> None:
        await self._sdk.close()

    async def call(
        self,
        *,
        endpoint: str,
        operation: str,
        request_context: dict[str, Any],
        call: Callable[[], Awaitable[Any]],
        capability_name: str | None = None,
    ) -> Any:
        last_exc: Exception | None = None
        for attempt in range(self._max_retries):
            try:
                result = await call()
                logger.info(
                    "WB transport success",
                    extra={
                        "wb_operation": operation,
                        "wb_endpoint": endpoint,
                        "wb_attempt": attempt + 1,
                        **request_context,
                    },
                )
                return result
            except WBAPIError as exc:
                error = self._normalize_error(
                    exc,
                    endpoint=endpoint,
                    capability_name=capability_name,
                )
                logger.warning(
                    "WB transport error",
                    extra={
                        "wb_operation": operation,
                        "wb_endpoint": endpoint,
                        "wb_attempt": attempt + 1,
                        "status_code": error.status_code,
                        "capability_name": capability_name,
                        **request_context,
                    },
                )
                if not error.retriable or attempt == self._max_retries - 1:
                    raise error from exc
                last_exc = error
                delay = max(float(error.retry_after_seconds or 0), self._compute_backoff(attempt))
                await self._sleep(delay)
            except Exception as exc:
                last_exc = exc
                if attempt == self._max_retries - 1:
                    raise WBTransportError(
                        message=str(exc),
                        endpoint=endpoint,
                        capability_name=capability_name,
                    ) from exc
                await self._sleep(self._compute_backoff(attempt))

        raise last_exc if last_exc else WBTransportError(message="Unexpected retry loop exit")

    @property
    def sdk(self) -> AsyncWBClient:
        return self._sdk

    def _normalize_error(
        self,
        exc: WBAPIError,
        *,
        endpoint: str,
        capability_name: str | None,
    ) -> WBTransportError:
        status_code = getattr(exc, "status_code", None)
        response_data = getattr(exc, "response_data", {}) or {}

        if status_code == 401:
            message = "Unauthorized: token missing, invalid, expired, or wrong category."
        elif status_code == 403:
            message = "Access denied: permissions or subscription are insufficient."
        elif status_code == 429:
            message = "Too many requests: retry later."
        elif status_code == 400:
            message = "Bad request: check parameters."
        elif status_code and status_code >= 500:
            message = "WB API server error."
        else:
            message = str(exc)

        return WBTransportError(
            message=message,
            status_code=status_code,
            endpoint=endpoint,
            retry_after_seconds=self._extract_retry_after(response_data),
            limits=self._extract_limits(response_data),
            capability_name=capability_name,
            is_capability_error=bool(
                capability_name and isinstance(exc, (WBAuthError, WBNotFoundError))
            ),
        )

    def _extract_retry_after(self, response_data: dict[str, Any]) -> int | None:
        for key in ("retryAfter", "retry_after", "x-ratelimit-retry"):
            value = response_data.get(key)
            if value is None:
                continue
            try:
                return int(value)
            except (TypeError, ValueError):
                return None
        return None

    def _extract_limits(self, response_data: dict[str, Any]) -> dict[str, Any]:
        limits: dict[str, Any] = {}
        mapping = {
            "x-ratelimit-limit": "x_ratelimit_limit",
            "x-ratelimit-remaining": "x_ratelimit_remaining",
            "x-ratelimit-reset": "x_ratelimit_reset",
            "x-ratelimit-retry": "x_ratelimit_retry",
        }
        for source_key, target_key in mapping.items():
            value = response_data.get(source_key) or response_data.get(target_key)
            if value is not None:
                limits[target_key] = value
        return limits

    def _compute_backoff(self, attempt: int) -> float:
        base = self._base_delay * (2**attempt)
        jitter = random.uniform(0.0, 0.25)
        return min(self._max_delay, base + jitter)
