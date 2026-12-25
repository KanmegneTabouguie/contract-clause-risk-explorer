"""Calibration collection + agreement, offline (stubs, no network)."""

from types import SimpleNamespace
from typing import Any

from contract_clause_risk_explorer.infrastructure.fixtures import load_gold_set
from evals.calibration import agreement, collect, render_worksheet


def _explore(readings: list[str]) -> Any:
    report = SimpleNamespace(
        risks=[SimpleNamespace(reading=r, kind="span") for r in readings],
        abstained=not readings,
    )
    return SimpleNamespace(run=lambda clause: report)


def test_collect_captures_judge_verdict() -> None:
    rows = collect(load_gold_set()[:2], _explore(["A risk"]), lambda gold, surfaced: True)
    assert len(rows) == 2
    assert rows[0]["judge_found"] is True
    assert rows[0]["surfaced"] == ["A risk"]
    assert "expected" in rows[0] and "clause" in rows[0]


def test_agreement_counts_only_human_scored_rows() -> None:
    rows = [
        {"judge_found": True, "human_found": True},
        {"judge_found": True, "human_found": False},
        {"judge_found": False},  # not yet scored by a human -> ignored
    ]
    a = agreement(rows)
    assert a["n"] == 2 and a["agree"] == 1 and a["agreement"] == 0.5


def test_worksheet_renders_each_item() -> None:
    rows = collect(load_gold_set()[:1], _explore([]), lambda gold, surfaced: False)
    ws = render_worksheet(rows)
    assert "judge_found: no" in ws and "human_found" in ws
