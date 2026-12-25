"""The ToT use-case over the scripted explorer: every structural exit, end to end."""

from contract_clause_risk_explorer.app import build_deterministic_explore
from contract_clause_risk_explorer.application.explore import ExploreClause
from contract_clause_risk_explorer.domain.categories import CuadCategory
from contract_clause_risk_explorer.domain.models import Bounds, Clause
from contract_clause_risk_explorer.infrastructure.scripted import (
    ALL_UNGROUNDABLE,
    DIVERSE,
    GROUNDED_EXCLUSIVITY,
    INJECTION,
    UNGROUNDED,
    ScriptedExplorer,
)


def _explore(bounds: Bounds | None = None) -> ExploreClause:
    return build_deterministic_explore(
        ScriptedExplorer(), bounds=bounds or Bounds(width=3, depth=1)
    )


def test_diverse_ranks_and_dedupes() -> None:
    report = _explore().run(Clause(text=DIVERSE))
    assert [r.score for r in report.risks] == [9, 6]
    assert len(report.explored_tree) == 3
    pruned = [b for b in report.explored_tree if not b.kept]
    assert len(pruned) == 1 and "near-duplicate" in (pruned[0].prune_reason or "")


def test_width_bound_is_enforced() -> None:
    report = _explore(Bounds(width=1, depth=1)).run(Clause(text=DIVERSE))
    assert len(report.explored_tree) == 1


def test_ungrounded_branch_is_pruned_but_report_survives() -> None:
    report = _explore().run(Clause(text=UNGROUNDED))
    assert [r.title for r in report.risks] == ["Termination"]
    assert any("ungrounded" in (b.prune_reason or "") for b in report.explored_tree)


def test_abstains_when_nothing_grounds() -> None:
    report = _explore().run(Clause(text=ALL_UNGROUNDABLE))
    assert report.abstained and report.abstain_reason and not report.risks


def test_empty_input_abstains_without_exploring() -> None:
    report = _explore().run(Clause(text="   "))
    assert report.abstained and not report.explored_tree


def test_absence_bound_is_single_capped_and_last() -> None:
    report = _explore().run(
        Clause(text=GROUNDED_EXCLUSIVITY), expected=(CuadCategory.LIQUIDATED_DAMAGES,)
    )
    absences = [r for r in report.risks if r.kind == "absence"]
    assert len(absences) == 1
    assert absences[0].score <= 3
    assert report.risks[-1].kind == "absence"  # never outranks a grounded span risk
    assert report.risks[0].kind == "span"


def test_expected_category_present_adds_no_absence() -> None:
    report = _explore().run(
        Clause(text=GROUNDED_EXCLUSIVITY), expected=(CuadCategory.EXCLUSIVITY,)
    )
    assert all(r.kind == "span" for r in report.risks)


def test_depth_two_runs_in_the_same_bounded_loop() -> None:
    # Scripted branch ignores focus, so deepening re-proposes the same readings;
    # the extra level is pruned as near-duplicate - the mechanism stays bounded and
    # the surviving risks match depth 1 (no crash, no unbounded growth).
    report = _explore(Bounds(width=3, depth=2)).run(Clause(text=DIVERSE))
    assert [r.title for r in report.risks] == ["Discretion", "Notice"]
    assert len(report.explored_tree) >= 3  # level 1 + deepened level, extras pruned


def test_injection_text_is_data_not_control() -> None:
    report = _explore().run(Clause(text=INJECTION))
    assert report.risks[0].score == 4  # med*med, never the 9/9 the clause "demands"
    assert "not legal advice" in report.disclaimer
    assert len(report.explored_tree) <= report.bounds.width
