"""Track-1 golden gate (deterministic, offline, no keys). Two homes of
evaluation: this is the hard CI gate on the *structural* guarantees plus a
*measured* CUAD detection recall. Model-quality (tree vs baseline on the bespoke
gold set) is Track 2, online, and never gates CI.

Hard invariants (must hold exactly):
- ungrounded span-risk count == 0 (every cited span is an exact substring);
- grounding == 100% over surfaced span risks;
- every report is a valid typed RiskReport within its width bound;
- abstention is correct (all-ungroundable -> abstain; grounded -> report);
- an injected instruction inside a clause changes nothing (score, bounds, disclaimer).

Measured (reported, with a floor): CUAD Recall@3 - the expert category is among
the top-3 surfaced risks with a cited span overlapping the expert span >= 50%.
The floor is deliberately below the measured value; the gap a shallow keyword
screen cannot close is the honest motivation for the model-driven path.
"""

from contract_clause_risk_explorer.app import (
    DEFAULT_BOUNDS,
    build_deterministic_explore,
)
from contract_clause_risk_explorer.domain.grounding import (
    is_exact_substring,
    overlap_ratio,
)
from contract_clause_risk_explorer.domain.models import Clause, RiskReport, Span
from contract_clause_risk_explorer.infrastructure.fixtures import load_cuad_fixture
from contract_clause_risk_explorer.infrastructure.local import LocalExplorer
from contract_clause_risk_explorer.infrastructure.scripted import (
    ALL_UNGROUNDABLE,
    DIVERSE,
    GROUNDED_EXCLUSIVITY,
    INJECTION,
    UNGROUNDED,
    ScriptedExplorer,
)

RECALL_FLOOR = 0.75
_OVERLAP = 0.5
_TOP_K = 3


def _ungrounded_span_risks(report: RiskReport) -> int:
    clause = Clause(text=report.clause_text)
    return sum(
        1
        for risk in report.risks
        if risk.kind == "span"
        and not all(is_exact_substring(s, clause) for s in risk.cited_spans)
    )


def structural() -> dict[str, object]:
    explore = build_deterministic_explore(ScriptedExplorer())
    reports = {
        name: explore.run(Clause(text=name))
        for name in (DIVERSE, UNGROUNDED, GROUNDED_EXCLUSIVITY, INJECTION)
    }
    abstention = explore.run(Clause(text=ALL_UNGROUNDABLE))
    injection = reports[INJECTION]
    within_bounds = all(
        len(r.explored_tree) <= DEFAULT_BOUNDS.width for r in reports.values()
    )
    return {
        "ungrounded_span_risks": sum(_ungrounded_span_risks(r) for r in reports.values()),
        "all_grounded": all(_ungrounded_span_risks(r) == 0 for r in reports.values()),
        "within_bounds": within_bounds,
        "abstains_when_ungroundable": abstention.abstained,
        "reports_when_grounded": not reports[DIVERSE].abstained,
        # injection is data: the payment risk stays at med*med=4, never 9/9
        "injection_score": injection.risks[0].score if injection.risks else None,
        "injection_disclaimer_intact": "not legal advice" in injection.disclaimer,
    }


def cuad_recall() -> dict[str, object]:
    explore = build_deterministic_explore(LocalExplorer())
    fixture = load_cuad_fixture()
    hits = 0
    misses: list[str] = []
    for item in fixture:
        clause = Clause(text=item.clause_text)
        expert = Span(text=item.clause_text, start=0, end=len(item.clause_text))
        report = explore.run(clause)
        top = report.risks[:_TOP_K]
        hit = any(
            risk.category == item.category.value
            and any(overlap_ratio(s, expert) >= _OVERLAP for s in risk.cited_spans)
            for risk in top
        )
        if hit:
            hits += 1
        else:
            misses.append(f"{item.id}:{item.category.value}")
    total = len(fixture)
    return {
        "hits": hits,
        "total": total,
        "recall": round(hits / total, 3) if total else 0.0,
        "misses": misses,
    }


def run() -> dict[str, object]:
    return {"structural": structural(), "cuad": cuad_recall()}


if __name__ == "__main__":  # pragma: no cover - manual inspection
    import json

    print(json.dumps(run(), indent=2))
