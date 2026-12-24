"""The gold set and the Track-2 harness, offline (stubbed completion + judge)."""

from types import SimpleNamespace
from typing import Any

from contract_clause_risk_explorer.infrastructure.fixtures import load_gold_set
from evals.track2 import build_llm_judge, render_table, run_track2


def test_gold_set_loads_and_is_well_formed() -> None:
    gold = load_gold_set()
    assert len(gold) >= 30
    assert all(g.riskier_reading and g.criterion and g.clause_text for g in gold)
    assert len({g.id for g in gold}) == len(gold)  # unique ids


def _stub_completion(found: bool) -> Any:
    # branch echoes a plausible reading grounded in the clause's first words;
    # score cites the opening words; judge returns the requested verdict.
    def complete(**kwargs: Any) -> Any:
        user = kwargs["messages"][-1]["content"]
        if '"surfaced"' in user:  # judge call
            content = '{"found": true}' if found else '{"found": false}'
        elif '"candidate"' in user:  # score call
            content = '{"likelihood":"high","impact":"high","quotes":["Either"]}'
        else:  # branch call: three readings so the tree fans out (baseline takes 1)
            content = (
                '{"readings":['
                '{"reading":"A scope risk","diversity_axis":"Scope"},'
                '{"reading":"A timing risk","diversity_axis":"Timing"},'
                '{"reading":"A remedy risk","diversity_axis":"Remedy"}]}'
            )
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=content))],
            usage=SimpleNamespace(prompt_tokens=50, completion_tokens=5),
        )

    return complete


def test_harness_runs_and_counts_tokens() -> None:
    complete = _stub_completion(found=True)
    judge = build_llm_judge("stub-judge", complete)
    out = run_track2(("tier-standard-azure",), complete=complete, judge=judge, limit=3)
    models = out["models"]
    assert isinstance(models, dict)
    result = models["tier-standard-azure"]
    assert result["n"] == 3
    assert result["tree_tokens"] > result["baseline_tokens"]  # tree makes more calls
    assert isinstance(out["table"], str) and "tier-standard-azure" in out["table"]


def test_judge_false_yields_zero_recall() -> None:
    complete = _stub_completion(found=False)
    judge = build_llm_judge("stub-judge", complete)
    out = run_track2(("tier-opensource",), complete=complete, judge=judge, limit=2)
    models = out["models"]
    assert isinstance(models, dict)
    assert models["tier-opensource"]["tree_recall"] == 0.0


def test_empty_surfaced_is_not_judged_found() -> None:
    gold = load_gold_set()[0]
    judge = build_llm_judge("stub-judge", _stub_completion(found=True))
    assert judge(gold, []) is False  # nothing surfaced -> never a hit


def test_render_table_has_a_row_per_model() -> None:
    from evals.track2 import ModelResult

    table = render_table(
        [ModelResult("m1", 10, 7, 5, 100, 50), ModelResult("m2", 10, 6, 6, 90, 45)]
    )
    assert "m1" in table and "m2" in table and "Lift" in table
