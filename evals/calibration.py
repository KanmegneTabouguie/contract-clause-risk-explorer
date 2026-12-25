"""Human calibration of the LLM judge (close the gap: judge-vs-human agreement).

Runs the real pipeline + the judge on a small sample, captures the clause, the authored
riskier reading, the surfaced readings and the judge's verdict into a worksheet a human
fills in. Then `agreement()` turns the filled worksheet into a single number: how often
the judge matched the human. Until that number exists, the judge's aggregates are
"trust but verify"; this is the verify.

Online, opt-in; collection logic is unit-tested offline with stubs.
"""

from typing import Any

from contract_clause_risk_explorer.app import DEFAULT_BOUNDS, FIXED_MOMENT, build_explore
from contract_clause_risk_explorer.domain.models import Clause
from contract_clause_risk_explorer.infrastructure.clock import FixedClock
from contract_clause_risk_explorer.infrastructure.fixtures import GoldClause, load_gold_set

from .track2 import JudgeFn, _default_completion, _readings, build_llm_judge


def collect(
    items: tuple[GoldClause, ...],
    explore: Any,
    judge: JudgeFn,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for g in items:
        surfaced = _readings(explore.run(Clause(text=g.clause_text)))
        found = judge(g, surfaced)
        rows.append(
            {
                "id": g.id,
                "category": g.category.value,
                "clause": g.clause_text,
                "expected": g.riskier_reading,
                "criterion": g.criterion,
                "surfaced": surfaced,
                "judge_found": found,
            }
        )
    return rows


def render_worksheet(rows: list[dict[str, Any]]) -> str:
    out = ["# Judge calibration worksheet", ""]
    out.append("For each item: does any *surfaced* reading capture the *expected* riskier")
    out.append("reading? Put y/n in `human_found`, then compare with `judge_found`.")
    out.append("")
    for r in rows:
        out.append(f"## {r['id']} - {r['category']}")
        out.append(f"- clause: {r['clause']}")
        out.append(f"- expected riskier reading: {r['expected']}")
        out.append(f"- surfaced: {r['surfaced'] or '(none / abstained)'}")
        out.append(f"- judge_found: {'yes' if r['judge_found'] else 'no'}")
        out.append("- human_found: ____   notes: ____")
        out.append("")
    return "\n".join(out)


def agreement(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Judge-vs-human agreement over rows that have a human_found in {True, False}."""
    scored = [r for r in rows if isinstance(r.get("human_found"), bool)]
    agree = sum(1 for r in scored if r["human_found"] == r["judge_found"])
    return {
        "n": len(scored),
        "agree": agree,
        "agreement": round(agree / len(scored), 3) if scored else 0.0,
    }


if __name__ == "__main__":  # pragma: no cover - online, opt-in
    import os
    from pathlib import Path

    from contract_clause_risk_explorer.infrastructure.live import LiteLLMExplorer
    from contract_clause_risk_explorer.infrastructure.settings import Settings

    settings = Settings.from_env()
    api_base = settings.litellm_base_url or None
    api_key = settings.litellm_api_key or None
    model = os.environ.get("CAL_MODEL", "openai/tier-standard-azure")
    judge_model = os.environ.get("CAL_JUDGE", "openai/tier-premium-azure")
    n = int(os.environ.get("CAL_N", "10"))

    explore = build_explore(
        LiteLLMExplorer(model, api_base=api_base, api_key=api_key),
        clock=FixedClock(FIXED_MOMENT),
        bounds=DEFAULT_BOUNDS,
    )
    judge = build_llm_judge(judge_model, _default_completion, api_base=api_base, api_key=api_key)
    rows = collect(load_gold_set()[:n], explore, judge)
    worksheet = render_worksheet(rows)
    path = Path("bench/calibration-worksheet.md")  # file, not a dir shadowing the module
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(worksheet, encoding="utf-8")
    print(worksheet)
    print(f"\nWrote {path}")
