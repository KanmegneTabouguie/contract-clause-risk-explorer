"""The LiteLLM adapter, exercised offline via a stubbed ``_ask`` (no network, no
key). The point under test is the grounding boundary: a model quote survives only
if it is an exact substring of the submitted clause.
"""

from contract_clause_risk_explorer.app import FIXED_MOMENT, build_explore
from contract_clause_risk_explorer.domain.models import Clause, RiskReport
from contract_clause_risk_explorer.infrastructure.clock import FixedClock
from contract_clause_risk_explorer.infrastructure.live import LiveExplorer


class _InventedQuote(LiveExplorer):
    def _ask(self, instruction: str, data: dict[str, object]) -> str:
        if "candidate" in data:
            return '{"likelihood":"high","impact":"high","quotes":["text not present"]}'
        return '{"readings":[{"reading":"Broad risk","diversity_axis":"Scope"}]}'


class _ValidQuote(LiveExplorer):
    def _ask(self, instruction: str, data: dict[str, object]) -> str:
        if "candidate" in data:
            return '{"likelihood":"med","impact":"high","quotes":["expire next month"]}'
        return '{"readings":[{"reading":"Short option window","diversity_axis":"Timing"}]}'


def _run(explorer: LiveExplorer, text: str) -> RiskReport:
    return build_explore(explorer, clock=FixedClock(FIXED_MOMENT)).run(Clause(text=text))


def test_invented_quote_is_rejected_and_abstains() -> None:
    report = _run(_InventedQuote("stub"), "Options expire next month.")
    assert report.abstained
    assert any("ungrounded" in (b.prune_reason or "") for b in report.explored_tree)


def test_verifiable_quote_grounds_a_risk() -> None:
    report = _run(_ValidQuote("stub"), "Options expire next month.")
    assert not report.abstained
    assert report.risks[0].cited_spans[0].text == "expire next month"
