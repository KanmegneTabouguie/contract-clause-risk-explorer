"""The depth>1 experiment harness, offline (stubbed completion + judge)."""

from types import SimpleNamespace
from typing import Any

from evals.depth import render_table, run_depth_experiment
from evals.track2 import build_llm_judge


def _stub() -> Any:
    def complete(**kwargs: Any) -> Any:
        user = kwargs["messages"][-1]["content"]
        if '"surfaced"' in user:
            content = '{"found": true}'
        elif '"candidate"' in user:
            content = '{"likelihood":"high","impact":"high","quotes":["Either"]}'
        else:
            content = (
                '{"readings":[{"reading":"A","diversity_axis":"X"},'
                '{"reading":"B","diversity_axis":"Y"},'
                '{"reading":"C","diversity_axis":"Z"},'
                '{"reading":"D","diversity_axis":"W"}]}'
            )
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=content))],
            usage=SimpleNamespace(prompt_tokens=40, completion_tokens=5),
        )

    return complete


def test_depth_experiment_runs_both_configs() -> None:
    complete = _stub()
    judge = build_llm_judge("stub", complete)
    out = run_depth_experiment(complete=complete, judge=judge, limit=3)
    results = out["results"]
    assert isinstance(results, list) and len(results) == 2
    labels = {r["label"] for r in results}
    assert labels == {"fan-out (W=4, D=1)", "depth (W=2, D=2)"}
    assert isinstance(out["table"], str) and "Recall" in out["table"]
    assert out["verdict"] in {
        "depth>1 beats fan-out",
        "fan-out wins or ties - depth>1 not kept",
    }


def test_render_table_lists_each_strategy() -> None:
    from evals.depth import DepthResult

    table = render_table([DepthResult("fan-out", 10, 8, 1000), DepthResult("depth", 10, 9, 1800)])
    assert "fan-out" in table and "depth" in table
