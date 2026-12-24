"""The ToT use-case. Validate groundable input, orchestrate the bounded search,
then rank or abstain - and, only against a declared expectation, add at most one
bounded ``absence`` flag. The use-case owns the safety contract; the model only
proposes and rates.
"""

from ..domain.abstain import (
    EMPTY,
    abstain_reason,
    is_groundable_input,
    surviving_span_risks,
)
from ..domain.categories import CuadCategory, instantiates
from ..domain.models import (
    Bounds,
    Branch,
    Clause,
    Risk,
    RiskReport,
)
from .ports import AuditPort, ClockPort, OrchestratorPort, TracePort


def _to_risk(branch: Branch) -> Risk:
    return Risk(
        title=branch.diversity_axis,
        category=branch.category,
        kind="span",
        reading=branch.reading,
        likelihood=branch.likelihood,
        impact=branch.impact,
        cited_spans=branch.cited_spans,
    )


def _absence_risk(category: CuadCategory) -> Risk:
    """A bounded, score-capped flag that an expected protection has no match.

    Capped at ``low`` likelihood (score <= 3) and always ranked after every
    grounded span risk, so it can never outrank verified text.
    """
    return Risk(
        title=f"Possible absence: {category.value}",
        category=category.value,
        kind="absence",
        reading=(
            f"No clause matching the expected '{category.value}' protection was "
            "detected (unverified; a human should confirm)."
        ),
        likelihood="low",
        impact="med",
        cited_spans=(),
    )


class ExploreClause:
    def __init__(
        self,
        orchestrator: OrchestratorPort,
        *,
        clock: ClockPort,
        trace: TracePort,
        audit: AuditPort,
        bounds: Bounds,
    ) -> None:
        self._orchestrator = orchestrator
        self._clock = clock
        self._trace = trace
        self._audit = audit
        self._bounds = bounds

    def run(
        self, clause: Clause, expected: tuple[CuadCategory, ...] = ()
    ) -> RiskReport:
        if not is_groundable_input(clause.text):  # refuse before any model call
            return self._emit(clause, (), (), EMPTY)

        with self._trace.span("explore"):
            tree = self._orchestrator.explore(clause, self._bounds)

        reason = abstain_reason(clause.text, tree)
        if reason is not None:
            return self._emit(clause, tree, (), reason)

        survivors = surviving_span_risks(tree)
        risks = sorted(
            (_to_risk(b) for b in survivors), key=lambda r: (-r.score, r.title)
        )
        risks.extend(self._absences(clause, survivors, expected))
        return self._emit(clause, tree, tuple(risks), None)

    def _absences(
        self,
        clause: Clause,
        survivors: tuple[Branch, ...],
        expected: tuple[CuadCategory, ...],
    ) -> tuple[Risk, ...]:
        if not expected:
            return ()
        present = {
            c
            for c in expected
            if any(b.category == c.value for b in survivors)
            or instantiates(clause.text, c)
        }
        missing = [c for c in expected if c not in present]
        return (_absence_risk(missing[0]),) if missing else ()  # bounded: at most one

    def _emit(
        self,
        clause: Clause,
        tree: tuple[Branch, ...],
        risks: tuple[Risk, ...],
        reason: str | None,
    ) -> RiskReport:
        report = RiskReport(
            created_at=self._clock.now(),
            clause_text=clause.text,
            risks=risks,
            abstained=reason is not None,
            abstain_reason=reason,
            explored_tree=tree,
            bounds=self._bounds,
        )
        self._audit.record(report)
        return report
