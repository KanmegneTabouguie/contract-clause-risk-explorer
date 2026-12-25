"""E10: depth>1 vs fan-out (online, directional). The ToT paper's premise is that
*deepening* a promising thought beats a flat fan-out at equal budget. We test it
honestly at matched leaf budget: fan-out (W=4, D=1) vs depth (W=2, D=2), same
explorer, same judge, on the bespoke gold set. Depth>1 is kept only if it beats
fan-out on recall of the riskier reading; the finding is reported either way.

Injectable completion + judge, so it is unit-tested offline with no network.
"""

from dataclasses import dataclass

from contract_clause_risk_explorer.app import FIXED_MOMENT, build_explore
from contract_clause_risk_explorer.domain.models import Bounds, Clause
from contract_clause_risk_explorer.infrastructure.clock import FixedClock
from contract_clause_risk_explorer.infrastructure.finops import CountingCompletion
from contract_clause_risk_explorer.infrastructure.fixtures import GoldClause, load_gold_set
from contract_clause_risk_explorer.infrastructure.live import CompletionFn, LiteLLMExplorer

from .track2 import JudgeFn, _readings, build_llm_judge

FAN_OUT = Bounds(width=4, depth=1)
DEPTH = Bounds(width=2, depth=2)


@dataclass(frozen=True)
class DepthResult:
    label: str
    n: int
    hits: int
    tokens: int
    errors: int = 0

    @property
    def recall(self) -> float:
        return round(self.hits / self.n, 3) if self.n else 0.0


def _run_config(
    model: str,
    gold: tuple[GoldClause, ...],
    bounds: Bounds,
    label: str,
    *,
    complete: CompletionFn,
    judge: JudgeFn,
    api_base: str | None,
    api_key: str | None,
) -> DepthResult:
    counter = CountingCompletion(complete)
    explore = build_explore(
        LiteLLMExplorer(model, complete=counter, api_base=api_base, api_key=api_key),
        clock=FixedClock(FIXED_MOMENT),
        bounds=bounds,
    )
    hits = errors = 0
    for case in gold:
        try:
            if judge(case, _readings(explore.run(Clause(text=case.clause_text)))):
                hits += 1
        except Exception:  # noqa: BLE001 - a flaky call costs one case, not the run
            errors += 1
    return DepthResult(label, len(gold), hits, counter.total_tokens, errors)


def render_table(results: list[DepthResult]) -> str:
    head = (
        "| Strategy | Recall | Tokens | Errors |\n"
        "|----------|--------|--------|--------|\n"
    )
    return head + "".join(
        f"| {r.label} | {r.recall} | {r.tokens} | {r.errors} |\n" for r in results
    )


def run_depth_experiment(
    model: str = "tier-standard-azure",
    *,
    complete: CompletionFn | None = None,
    judge: JudgeFn | None = None,
    judge_model: str = "tier-standard-azure",
    limit: int | None = None,
    api_base: str | None = None,
    api_key: str | None = None,
) -> dict[str, object]:
    from .track2 import _default_completion

    if complete is None:
        from contract_clause_risk_explorer.infrastructure.settings import Settings

        settings = Settings.from_env()
        api_base = settings.litellm_base_url or None
        api_key = settings.litellm_api_key or None
    complete = complete or _default_completion
    judge = judge or build_llm_judge(judge_model, complete, api_base=api_base, api_key=api_key)
    gold = load_gold_set()[:limit] if limit else load_gold_set()
    results = [
        _run_config(model, gold, FAN_OUT, "fan-out (W=4, D=1)",
                    complete=complete, judge=judge, api_base=api_base, api_key=api_key),
        _run_config(model, gold, DEPTH, "depth (W=2, D=2)",
                    complete=complete, judge=judge, api_base=api_base, api_key=api_key),
    ]
    fan, dep = results
    verdict = (
        "depth>1 beats fan-out" if dep.recall > fan.recall
        else "fan-out wins or ties - depth>1 not kept"
    )
    return {"results": [r.__dict__ | {"recall": r.recall} for r in results],
            "table": render_table(results), "verdict": verdict}


if __name__ == "__main__":  # pragma: no cover - online, opt-in
    import json
    import os

    from contract_clause_risk_explorer.infrastructure.observability import enable_langfuse
    from contract_clause_risk_explorer.infrastructure.settings import Settings

    if enable_langfuse(Settings.from_env()):
        print("Langfuse tracing: ON")
    out = run_depth_experiment(
        model=os.environ.get("DEPTH_MODEL", "openai/tier-standard-azure"),
        judge_model=os.environ.get("DEPTH_JUDGE", "openai/tier-premium-azure"),
        limit=int(os.environ.get("DEPTH_LIMIT", "0")) or None,
    )
    print(out["table"])
    print("verdict:", out["verdict"])
    print(json.dumps(out["results"], indent=1))
