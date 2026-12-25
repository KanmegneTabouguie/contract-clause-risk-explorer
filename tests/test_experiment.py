"""Langfuse experiment task/evaluator factories, offline (no client, no network)."""

from types import SimpleNamespace
from typing import Any

from evals.experiment import build_evaluator, build_task


def _fake_explore(readings: list[str]) -> Any:
    risks = [SimpleNamespace(reading=r, kind="span") for r in readings]
    report = SimpleNamespace(risks=risks, abstained=not readings)
    return SimpleNamespace(run=lambda clause: report)


def test_task_returns_surfaced_readings() -> None:
    task = build_task(_fake_explore(["A scope risk", "A timing risk"]))
    out = task(item=SimpleNamespace(input="Some clause text."))
    assert out["readings"] == ["A scope risk", "A timing risk"]
    assert out["abstained"] is False


def test_evaluator_scores_1_when_judge_finds_it() -> None:
    evaluator = build_evaluator(lambda gold, readings: True)
    ev = evaluator(
        input="Some clause text.",
        output={"readings": ["A scope risk"]},
        expected_output="The riskier reading",
        metadata={"id": "g1", "category": "Exclusivity", "criterion": "why"},
    )
    assert ev["name"] == "riskier_reading_found"
    assert ev["value"] == 1.0 and ev["comment"] == "found"


def test_evaluator_scores_0_when_judge_misses() -> None:
    evaluator = build_evaluator(lambda gold, readings: False)
    ev = evaluator(
        input="Some clause text.",
        output={"readings": []},
        expected_output="The riskier reading",
        metadata={"id": "g2", "category": "Audit Rights", "criterion": "why"},
    )
    assert ev["value"] == 0.0 and ev["comment"] == "missed"
