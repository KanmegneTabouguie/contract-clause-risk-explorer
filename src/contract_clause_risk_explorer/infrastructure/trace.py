"""Tracing adapters. ``NoopTrace`` (Null Object) is the default - offline, CI and
eval need no Langfuse. A real Langfuse ``TracePort`` would emit spans only (the
gateway owns generations, so each LLM call is logged exactly once); it is not
built in the MVP-core.
"""

from collections.abc import Iterator
from contextlib import contextmanager


class NoopTrace:
    @contextmanager
    def span(self, name: str) -> Iterator[None]:
        yield

    def flush(self) -> None:
        return
