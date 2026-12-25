"""Ports (Protocols). The core depends on these; adapters live in
``infrastructure``. Keeping them structural (no ABC inheritance) lets the
scripted fakes and the LiteLLM adapter satisfy the same shape without coupling.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from typing import Protocol

from ..domain.models import (
    Bounds,
    Branch,
    CandidateReading,
    Clause,
    HumanReview,
    RatedReading,
    RiskReport,
)


class ExplorerLlmPort(Protocol):
    """The two model-driven steps of the tree: propose, then rate.

    ``focus`` lets depth>1 deepen a surviving reading into sub-readings; depth 1
    (the MVP) always passes ``None``.
    """

    def branch(
        self, clause: Clause, width: int, focus: str | None = None
    ) -> list[CandidateReading]: ...
    def score(self, clause: Clause, candidate: CandidateReading) -> RatedReading: ...


class OrchestratorPort(Protocol):
    """Runs the bounded branch -> score+ground -> prune loop into a tree."""

    def explore(self, clause: Clause, bounds: Bounds) -> tuple[Branch, ...]: ...


class ClockPort(Protocol):
    def now(self) -> datetime: ...


class TracePort(Protocol):
    @contextmanager
    def span(self, name: str) -> Iterator[None]: ...
    def flush(self) -> None: ...


class AuditPort(Protocol):
    def record(self, report: RiskReport) -> None: ...
    def record_review(self, review: HumanReview) -> None: ...
