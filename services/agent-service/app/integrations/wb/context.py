import contextvars
import hashlib
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Iterator


@dataclass(frozen=True)
class WBUserContext:
    user_id: str
    session_id: str
    api_token: str
    token_fingerprint: str

    @property
    def cache_scope(self) -> str:
        return f"wb:{self.user_id}:{self.token_fingerprint}"


_CURRENT_WB_USER_CONTEXT: contextvars.ContextVar[WBUserContext | None] = contextvars.ContextVar(
    "current_wb_user_context",
    default=None,
)


def build_wb_user_context(user_id: str, session_id: str, api_token: str) -> WBUserContext:
    token_hash = hashlib.sha256(api_token.encode("utf-8")).hexdigest()[:12]
    return WBUserContext(
        user_id=user_id.strip(),
        session_id=session_id.strip(),
        api_token=api_token,
        token_fingerprint=token_hash,
    )


@contextmanager
def bind_wb_user_context(context: WBUserContext) -> Iterator[WBUserContext]:
    token = _CURRENT_WB_USER_CONTEXT.set(context)
    try:
        yield context
    finally:
        _CURRENT_WB_USER_CONTEXT.reset(token)


def get_current_wb_user_context() -> WBUserContext | None:
    return _CURRENT_WB_USER_CONTEXT.get()
