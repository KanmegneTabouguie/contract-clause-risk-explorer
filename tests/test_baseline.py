"""The fair single-pass baseline shares the grounding gate; it just does not explore."""

from contract_clause_risk_explorer.app import FIXED_MOMENT
from contract_clause_risk_explorer.application.baseline import SinglePassBaseline
from contract_clause_risk_explorer.domain.models import Clause
from contract_clause_risk_explorer.infrastructure.clock import FixedClock
from contract_clause_risk_explorer.infrastructure.scripted import (
    ALL_UNGROUNDABLE,
    DIVERSE,
    ScriptedExplorer,
)


def _baseline() -> SinglePassBaseline:
    return SinglePassBaseline(ScriptedExplorer(), clock=FixedClock(FIXED_MOMENT))


def test_baseline_reports_single_grounded_risk() -> None:
    report = _baseline().run(Clause(text=DIVERSE))
    assert len(report.risks) == 1 and report.risks[0].cited_spans
    assert report.bounds.width == 1  # no tree: one best-effort reading


def test_baseline_abstains_when_ungrounded() -> None:
    report = _baseline().run(Clause(text=ALL_UNGROUNDABLE))
    assert report.abstained and not report.risks
