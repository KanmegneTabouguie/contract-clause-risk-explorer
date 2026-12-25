"""Hybrid eval, soft lane -> Langfuse Datasets + Experiments (the report artifact).

The deterministic gate stays bespoke (evals/golden.py, a CI merge gate on code-level
invariants). This module hands the *soft* model-quality lane to the tool: it pushes the
bespoke gold set as a Langfuse **Dataset** and logs a Tree-of-Thoughts run as a Langfuse
**Experiment**, so the per-item scores and the run-vs-run comparison live in a shareable
dashboard instead of only a printed table. One shared dataset; bespoke for the gate, tool
for the comparison.

Online, opt-in. Needs the gateway (`LITELLM_*`) and Langfuse keys pointed at the
ingestion host. The task/evaluator are factored so they unit-test offline with stubs.
"""

from typing import Any

from contract_clause_risk_explorer.app import DEFAULT_BOUNDS, FIXED_MOMENT, build_explore
from contract_clause_risk_explorer.domain.categories import CuadCategory
from contract_clause_risk_explorer.domain.models import Clause
from contract_clause_risk_explorer.infrastructure.clock import FixedClock
from contract_clause_risk_explorer.infrastructure.fixtures import GoldClause, load_gold_set

from .track2 import JudgeFn, _default_completion, _readings, build_llm_judge

DATASET_NAME = "clause-risk-gold"


def build_task(explore: Any) -> Any:
    """A Langfuse task: run the tree on the clause, return its surfaced readings."""

    def task(*, item: Any, **kwargs: Any) -> dict[str, Any]:
        report = explore.run(Clause(text=item.input))
        return {
            "readings": _readings(report),
            "abstained": report.abstained,
        }

    return task


def build_evaluator(judge: JudgeFn) -> Any:
    """A Langfuse evaluator: did the run surface the authored riskier reading?"""

    def evaluator(
        *,
        input: Any,
        output: Any,
        expected_output: Any,
        metadata: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        meta = metadata or {}
        gold = GoldClause(
            id=str(meta.get("id", "item")),
            category=CuadCategory(meta["category"]),
            clause_text=input,
            riskier_reading=expected_output,
            criterion=str(meta.get("criterion", "")),
        )
        found = judge(gold, output["readings"])
        return {
            "name": "riskier_reading_found",
            "value": 1.0 if found else 0.0,
            "comment": "found" if found else "missed",
        }

    return evaluator


def _ensure_dataset(client: Any, gold: tuple[GoldClause, ...]) -> None:
    try:
        client.create_dataset(
            name=DATASET_NAME,
            description="Bespoke ambiguous-clause gold set (CUAD text, authored riskier readings).",
        )
    except Exception:  # noqa: BLE001, S110 - dataset already exists is fine (idempotent)
        pass
    for g in gold:
        client.create_dataset_item(
            dataset_name=DATASET_NAME,
            id=g.id,  # stable id -> upsert, safe to re-run
            input=g.clause_text,
            expected_output=g.riskier_reading,
            metadata={"id": g.id, "category": g.category.value, "criterion": g.criterion},
        )


def run(
    model: str = "openai/tier-standard-azure",
    *,
    judge_model: str = "openai/tier-premium-azure",
    limit: int | None = None,
) -> Any:  # pragma: no cover - online, opt-in
    from langfuse import Langfuse

    from contract_clause_risk_explorer.infrastructure.settings import Settings

    settings = Settings.from_env()
    api_base = settings.litellm_base_url or None
    api_key = settings.litellm_api_key or None
    client = Langfuse(
        public_key=settings.langfuse_public_key,
        secret_key=settings.langfuse_secret_key,
        host=settings.langfuse_host,
    )

    gold = load_gold_set()[:limit] if limit else load_gold_set()
    _ensure_dataset(client, gold)
    dataset = client.get_dataset(DATASET_NAME)
    items = list(dataset.items)[:limit] if limit else list(dataset.items)

    from contract_clause_risk_explorer.infrastructure.live import LiteLLMExplorer

    explore = build_explore(
        LiteLLMExplorer(model, api_base=api_base, api_key=api_key),
        clock=FixedClock(FIXED_MOMENT),
        bounds=DEFAULT_BOUNDS,
    )
    judge = build_llm_judge(judge_model, _default_completion, api_base=api_base, api_key=api_key)

    result = client.run_experiment(
        name="Clause risk - Tree of Thoughts",
        run_name=f"tot-{model.split('/')[-1]}",
        description="ToT surfaces the riskier reading; scored by an LLM judge.",
        data=items,
        task=build_task(explore),
        evaluators=[build_evaluator(judge)],
    )
    client.flush()
    return result


if __name__ == "__main__":  # pragma: no cover - online, opt-in
    import os

    res = run(
        model=os.environ.get("EXP_MODEL", "openai/tier-standard-azure"),
        judge_model=os.environ.get("EXP_JUDGE", "openai/tier-premium-azure"),
        limit=int(os.environ.get("EXP_LIMIT", "0")) or None,
    )
    print("Experiment run:", getattr(res, "run_name", "?"))
    print("Items:", len(getattr(res, "item_results", [])))
