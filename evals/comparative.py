"""Comparative harness (S4.2): run the Tree-of-Thoughts use-case and the fair
single-pass baseline on the *same* clause through the *same* explorer, so the
only difference is exploration. Offline the measurable delta is structural (both
share the grounding gate, so both are grounded or both abstain; the tree may
surface more readings). Whether the extra readings are actually *riskier* is an
online, model-quality question (Track 2).
"""

from dataclasses import dataclass

from contract_clause_risk_explorer.app import DEFAULT_BOUNDS, FIXED_MOMENT, build_explore
from contract_clause_risk_explorer.application.baseline import SinglePassBaseline
from contract_clause_risk_explorer.application.ports import ClockPort, ExplorerLlmPort
from contract_clause_risk_explorer.domain.models import Bounds, Clause, RiskReport
from contract_clause_risk_explorer.infrastructure.clock import FixedClock


@dataclass(frozen=True)
class Comparison:
    clause_text: str
    tree: RiskReport
    baseline: RiskReport

    @property
    def extra_readings(self) -> int:
        """How many more grounded risks the tree surfaces than the baseline."""
        return len(self.tree.risks) - len(self.baseline.risks)

    @property
    def structural_parity(self) -> bool:
        """Both share the grounding gate: either both abstain or neither does."""
        return self.tree.abstained == self.baseline.abstained


def compare(
    clause: Clause,
    explorer: ExplorerLlmPort,
    *,
    clock: ClockPort | None = None,
    bounds: Bounds = DEFAULT_BOUNDS,
) -> Comparison:
    clock = clock or FixedClock(FIXED_MOMENT)
    tree = build_explore(explorer, clock=clock, bounds=bounds).run(clause)
    baseline = SinglePassBaseline(explorer, clock=clock).run(clause)
    return Comparison(clause_text=clause.text, tree=tree, baseline=baseline)
