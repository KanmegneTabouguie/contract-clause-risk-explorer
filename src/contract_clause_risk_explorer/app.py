"""Composition root. Wires the use-case to a chosen explorer and the default
offline adapters (system clock, no-op trace, in-memory audit). Callers that need
determinism (tests, the golden gate) inject their own clock and bounds.
"""

from datetime import datetime

from .application.explore import ExploreClause
from .application.orchestrator import BoundedLoopOrchestrator
from .application.ports import ClockPort, ExplorerLlmPort, TracePort
from .domain.models import Bounds
from .infrastructure.audit import InMemoryAudit
from .infrastructure.clock import FixedClock, SystemClock
from .infrastructure.trace import NoopTrace

DEFAULT_BOUNDS = Bounds(width=3, depth=1)
# A stable moment for reproducible offline reports.
FIXED_MOMENT = datetime.fromisoformat("2026-01-01T00:00:00+00:00")


def build_explorer(model: str | None) -> ExplorerLlmPort:
    """The offline local screen by default; a LiteLLM explorer when a model is set.

    Gateway credentials and the token cap come from the environment (``Settings``);
    the model string overrides the configured tier when given explicitly.
    """
    if model:
        from .infrastructure.live import LiteLLMExplorer
        from .infrastructure.settings import Settings

        settings = Settings.from_env()
        return LiteLLMExplorer(
            model,
            max_tokens=settings.bounds.max_tokens or 800,
            api_base=settings.litellm_base_url or None,
            api_key=settings.litellm_api_key or None,
        )
    from .infrastructure.local import LocalExplorer

    return LocalExplorer()


def build_explore(
    explorer: ExplorerLlmPort,
    *,
    clock: ClockPort | None = None,
    bounds: Bounds = DEFAULT_BOUNDS,
    audit: InMemoryAudit | None = None,
    trace: TracePort | None = None,
) -> ExploreClause:
    return ExploreClause(
        BoundedLoopOrchestrator(explorer),
        clock=clock or SystemClock(),
        trace=trace or NoopTrace(),
        audit=audit or InMemoryAudit(),
        bounds=bounds,
    )


def build_deterministic_explore(
    explorer: ExplorerLlmPort, *, bounds: Bounds = DEFAULT_BOUNDS
) -> ExploreClause:
    """A fully reproducible pipeline (fixed clock) for the golden gate."""
    return build_explore(explorer, clock=FixedClock(FIXED_MOMENT), bounds=bounds)
