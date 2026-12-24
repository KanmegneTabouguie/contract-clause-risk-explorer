"""The Langfuse tracer is a Null Object when disabled or unconfigured: no client,
no spans, safe offline. The use-case still runs through its ``span`` context.
"""

from contract_clause_risk_explorer.app import FIXED_MOMENT, build_explore
from contract_clause_risk_explorer.domain.models import Clause
from contract_clause_risk_explorer.infrastructure.clock import FixedClock
from contract_clause_risk_explorer.infrastructure.langfuse_trace import (
    LangfuseTrace,
    build_trace,
)
from contract_clause_risk_explorer.infrastructure.scripted import DIVERSE, ScriptedExplorer
from contract_clause_risk_explorer.infrastructure.settings import Settings


def test_disabled_tracer_is_noop() -> None:
    trace = LangfuseTrace(enabled=False, public_key="", secret_key="", host="")
    with trace.span("explore"):
        pass
    trace.flush()  # no client: both are no-ops


def test_build_trace_from_disabled_settings_has_no_client() -> None:
    settings = Settings.from_env()  # LANGFUSE_ENABLED defaults to false
    trace = build_trace(settings)
    assert trace._client is None


def test_report_runs_through_tracer_span() -> None:
    trace = LangfuseTrace(enabled=False, public_key="", secret_key="", host="")
    explore = build_explore(
        ScriptedExplorer(), clock=FixedClock(FIXED_MOMENT), trace=trace
    )
    report = explore.run(Clause(text=DIVERSE))
    assert not report.abstained and report.risks
