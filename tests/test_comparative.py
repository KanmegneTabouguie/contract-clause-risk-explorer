"""The comparative harness and FinOps counting, offline."""

from types import SimpleNamespace
from typing import Any

from contract_clause_risk_explorer.domain.models import Clause
from contract_clause_risk_explorer.infrastructure.finops import CountingCompletion
from contract_clause_risk_explorer.infrastructure.live import LiteLLMExplorer
from contract_clause_risk_explorer.infrastructure.scripted import DIVERSE, ScriptedExplorer
from evals.comparative import compare


def test_tree_surfaces_at_least_as_many_readings_with_parity() -> None:
    result = compare(Clause(text=DIVERSE), ScriptedExplorer())
    assert not result.tree.abstained and not result.baseline.abstained
    assert result.structural_parity
    assert result.extra_readings >= 1  # the tree finds a second axis the baseline cannot


def _fake_completion(usage_tokens: int) -> Any:
    reading = '{"readings":[{"reading":"Short window","diversity_axis":"Timing"}]}'
    score = '{"likelihood":"med","impact":"high","quotes":["expire next month"]}'

    def complete(**kwargs: Any) -> Any:
        user = kwargs["messages"][-1]["content"]
        content = score if '"candidate"' in user else reading
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=content))],
            usage=SimpleNamespace(prompt_tokens=usage_tokens, completion_tokens=10),
        )

    return complete


def test_finops_counts_usage_per_call() -> None:
    counter = CountingCompletion(_fake_completion(100))
    explorer = LiteLLMExplorer("stub", complete=counter)
    explorer.branch(Clause(text="Options expire next month."), 3)
    explorer.score(
        Clause(text="Options expire next month."),
        explorer.branch(Clause(text="Options expire next month."), 3)[0],
    )
    assert counter.calls == 3  # two branch calls + one score call above
    assert counter.total_tokens == 3 * (100 + 10)
    assert counter.usages[0].model == "stub"
