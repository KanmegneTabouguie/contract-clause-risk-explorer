"""The fair single-pass baseline (Strategy). Same rubric and same grounding gate
as the tree, but it asks the model for the *single riskiest* reading and stops -
a strong best-effort, not a strawman. The comparison (tree vs baseline) is only
honest if the baseline shares every rail; the sole difference is the absence of
exploration. Measuring whether the tree actually surfaces a riskier reading is an
online, model-quality question (Track 2), not a deterministic gate.
"""

from ..domain.abstain import EMPTY, NO_GROUNDED, is_groundable_input
from ..domain.grounding import is_exact_substring
from ..domain.models import Bounds, Branch, Clause, Risk, RiskReport
from .ports import ClockPort, ExplorerLlmPort

_BOUNDS = Bounds(width=1, depth=1)


class SinglePassBaseline:
    def __init__(self, llm: ExplorerLlmPort, *, clock: ClockPort) -> None:
        self._llm = llm
        self._clock = clock

    def run(self, clause: Clause) -> RiskReport:
        if not is_groundable_input(clause.text):
            return self._report(clause, (), (), EMPTY)

        candidates = self._llm.branch(clause, _BOUNDS.width)
        if not candidates:
            return self._report(clause, (), (), NO_GROUNDED)

        candidate = candidates[0]
        rated = self._llm.score(clause, candidate)
        cited = tuple(
            s for s in rated.candidate_spans if is_exact_substring(s, clause)
        )
        branch = Branch(
            reading=candidate.reading,
            diversity_axis=candidate.diversity_axis,
            kind=candidate.kind,
            category=candidate.category,
            likelihood=rated.likelihood,
            impact=rated.impact,
            cited_spans=cited,
            kept=bool(cited),
            prune_reason=None if cited else "ungrounded: no verified citation",
        )
        if not cited:
            return self._report(clause, (branch,), (), NO_GROUNDED)
        risk = Risk(
            title=branch.diversity_axis,
            category=branch.category,
            kind="span",
            reading=branch.reading,
            likelihood=branch.likelihood,
            impact=branch.impact,
            cited_spans=cited,
        )
        return self._report(clause, (branch,), (risk,), None)

    def _report(
        self,
        clause: Clause,
        tree: tuple[Branch, ...],
        risks: tuple[Risk, ...],
        reason: str | None,
    ) -> RiskReport:
        return RiskReport(
            created_at=self._clock.now(),
            clause_text=clause.text,
            risks=risks,
            abstained=reason is not None,
            abstain_reason=reason,
            explored_tree=tree,
            bounds=_BOUNDS,
        )
