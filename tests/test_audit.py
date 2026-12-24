"""The in-memory audit is fail-closed: a review cannot attach to an absent report."""

import pytest

from contract_clause_risk_explorer.app import FIXED_MOMENT, build_explore
from contract_clause_risk_explorer.domain.models import Clause, HumanReview
from contract_clause_risk_explorer.infrastructure.audit import InMemoryAudit
from contract_clause_risk_explorer.infrastructure.clock import FixedClock
from contract_clause_risk_explorer.infrastructure.scripted import DIVERSE, ScriptedExplorer


def test_record_and_review_roundtrip() -> None:
    audit = InMemoryAudit()
    explore = build_explore(ScriptedExplorer(), clock=FixedClock(FIXED_MOMENT), audit=audit)
    report = explore.run(Clause(text=DIVERSE))
    assert audit.get(report.report_id) is report

    review = HumanReview(
        report_id=report.report_id,
        decision="escalate",
        reviewer="counsel",
        decided_at=FIXED_MOMENT,
    )
    audit.record_review(review)
    assert audit.review_of(report.report_id) is review


def test_review_without_report_is_rejected() -> None:
    audit = InMemoryAudit()
    orphan = HumanReview(
        report_id="missing", decision="dismiss", reviewer="x", decided_at=FIXED_MOMENT
    )
    with pytest.raises(KeyError):
        audit.record_review(orphan)
