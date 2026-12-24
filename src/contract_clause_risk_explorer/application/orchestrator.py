"""The bounded Tree-of-Thoughts loop (Strategy + Template Method).

Fixed skeleton, only branch/score vary (the model steps): propose up to ``W``
diverse readings, rate and *ground* each (claimed spans survive only if they are
exact substrings), then prune. The width bound is enforced here, not trusted to
the model. Depth is 1 in the MVP; a depth>1 expansion (E10) would recurse on
survivors inside this same loop - no framework change. This is pure logic, so it
lives in the application layer; a LangGraph implementation of ``OrchestratorPort``
would be the infrastructure variant.
"""

from itertools import islice

from ..domain.grounding import is_exact_substring
from ..domain.models import Bounds, Branch, Clause
from ..domain.prune import prune
from .ports import ExplorerLlmPort


class BoundedLoopOrchestrator:
    def __init__(self, llm: ExplorerLlmPort) -> None:
        self._llm = llm

    def explore(self, clause: Clause, bounds: Bounds) -> tuple[Branch, ...]:
        branches: list[Branch] = []
        for candidate in islice(self._llm.branch(clause, bounds.width), bounds.width):
            rated = self._llm.score(clause, candidate)
            cited = tuple(
                span
                for span in rated.candidate_spans
                if is_exact_substring(span, clause)
            )
            branches.append(
                Branch(
                    reading=candidate.reading,
                    diversity_axis=candidate.diversity_axis,
                    kind=candidate.kind,
                    category=candidate.category,
                    likelihood=rated.likelihood,
                    impact=rated.impact,
                    cited_spans=cited,
                    kept=True,
                )
            )
        return prune(tuple(branches))
