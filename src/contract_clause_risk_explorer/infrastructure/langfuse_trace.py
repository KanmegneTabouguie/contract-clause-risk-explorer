"""Langfuse ``TracePort`` (S7.1): emits **spans only** (branch / score / prune).
Generations are owned by the LiteLLM gateway, so each LLM call is logged exactly
once - tracing here never creates generations. Disabled or unconfigured, it is a
pure Null Object (the same as ``NoopTrace``), so offline, CI and eval runs are
unaffected. Langfuse is imported lazily and only when enabled.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from .settings import Settings


class LangfuseTrace:
    def __init__(
        self, *, enabled: bool, public_key: str, secret_key: str, host: str
    ) -> None:
        self._client: Any = None
        if enabled and public_key and secret_key:
            try:
                from langfuse import Langfuse

                self._client = Langfuse(
                    public_key=public_key, secret_key=secret_key, host=host
                )
            except Exception:  # noqa: BLE001 - tracing is best-effort, never fatal
                self._client = None

    @contextmanager
    def span(self, name: str) -> Iterator[None]:
        if self._client is None:
            yield
            return
        span = self._client.span(name=name)
        try:
            yield
        finally:
            span.end()

    def flush(self) -> None:
        if self._client is not None:
            self._client.flush()


def build_trace(settings: Settings) -> LangfuseTrace:
    return LangfuseTrace(
        enabled=settings.langfuse_enabled,
        public_key=settings.langfuse_public_key,
        secret_key=settings.langfuse_secret_key,
        host=settings.langfuse_host,
    )
