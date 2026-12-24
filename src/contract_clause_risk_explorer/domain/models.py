"""Value objects (frozen, self-validating pydantic). Equality is by value.

Vocabulary:
- ``CandidateReading`` / ``RatedReading`` are the model's raw proposals (an
  interpretation, then a rating with *claimed* spans) - untrusted until grounded.
- ``Branch`` is a scored, grounding-checked node of the explored tree.
- ``Risk`` is a surviving, ranked, cited flag in the final report.
A ``span`` risk must cite exact substrings; an ``absence`` risk cites nothing and
is bounded (see domain.abstain / application.explore).
"""

from datetime import datetime
from typing import Annotated, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, computed_field

from .rubric import Level, score

RiskKind = Literal["span", "absence"]
Decision = Literal["accept_flags", "dismiss", "escalate"]

DISCLAIMER = (
    "Advisory screening flags for human review. Scores are estimates, not "
    "probabilities. This report is not legal advice."
)


class Model(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)


class Clause(Model):
    text: str
    contract_type: str | None = None


class Span(Model):
    text: Annotated[str, Field(min_length=1)]
    start: Annotated[int, Field(ge=0)]
    end: Annotated[int, Field(gt=0)]


class CandidateReading(Model):
    """A proposed interpretation before any grounding or scoring."""

    reading: Annotated[str, Field(min_length=1)]
    diversity_axis: str
    kind: RiskKind = "span"
    category: str = "other"


class RatedReading(Model):
    """The model's rating of a candidate, with *claimed* (ungrounded) spans."""

    likelihood: Level
    impact: Level
    candidate_spans: tuple[Span, ...] = ()


class Branch(Model):
    """A node of the explored tree after scoring and grounding."""

    reading: Annotated[str, Field(min_length=1)]
    diversity_axis: str
    kind: RiskKind
    category: str
    likelihood: Level
    impact: Level
    cited_spans: tuple[Span, ...]
    kept: bool
    prune_reason: str | None = None

    @computed_field  # type: ignore[prop-decorator]
    @property
    def score(self) -> int:
        return score(self.likelihood, self.impact)


class Risk(Model):
    """A surviving, ranked flag in the report."""

    title: str
    category: str
    kind: RiskKind
    reading: str
    likelihood: Level
    impact: Level
    cited_spans: tuple[Span, ...]

    @computed_field  # type: ignore[prop-decorator]
    @property
    def score(self) -> int:
        return score(self.likelihood, self.impact)


class Bounds(Model):
    """The search envelope. ``max_tokens`` is enforced by the live adapter."""

    width: Annotated[int, Field(ge=1)]
    depth: Annotated[int, Field(ge=1)] = 1
    max_tokens: int | None = None


class RiskReport(Model):
    report_id: str = Field(default_factory=lambda: str(uuid4()))
    created_at: datetime
    clause_text: str
    risks: tuple[Risk, ...]
    abstained: bool
    abstain_reason: str | None
    explored_tree: tuple[Branch, ...]
    bounds: Bounds
    disclaimer: str = DISCLAIMER


class HumanReview(Model):
    report_id: str
    decision: Decision
    reviewer: Annotated[str, Field(min_length=1)]
    note: str = ""
    decided_at: datetime
