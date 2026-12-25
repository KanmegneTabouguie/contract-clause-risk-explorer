"""Deterministic, offline ``ExplorerLlmPort`` backed by the CUAD category screens.

This is the no-key explorer the Track-1 CUAD recall gate runs over: it proposes
one reading per detected high-risk category and cites the sentence that triggered
it (so exceptions and negations stay visible). Each hit is a review cue, never a
legal conclusion, and the screen is shallow by design - the LiteLLM explorer
exists to catch what keywords cannot.
"""

from ..domain.categories import CuadCategory, detect_categories, match_bounds
from ..domain.models import CandidateReading, Clause, RatedReading, Span
from ..domain.rubric import Level

# Per-category review prompt + impact. Likelihood is a fixed "med" offline: the
# screen signals presence, not probability.
_READINGS: dict[CuadCategory, tuple[str, Level]] = {
    CuadCategory.NON_COMPETE: (
        "Review the activities, territory and duration the restraint covers.",
        "high",
    ),
    CuadCategory.EXCLUSIVITY: (
        "Review which dealings are locked to one party and any carve-outs.",
        "high",
    ),
    CuadCategory.ANTI_ASSIGNMENT: (
        "Review whose consent a transfer or change of control requires.",
        "med",
    ),
    CuadCategory.TERMINATION_FOR_CONVENIENCE: (
        "Review who may exit at will, the notice owed and surviving obligations.",
        "high",
    ),
    CuadCategory.LIQUIDATED_DAMAGES: (
        "Review the pre-set amount payable and whether it is the sole remedy.",
        "high",
    ),
    CuadCategory.CAP_ON_LIABILITY: (
        "Review what the cap covers and which liabilities it carves out.",
        "high",
    ),
    CuadCategory.UNCAPPED_LIABILITY: (
        "Review which losses are left uncapped or excluded entirely.",
        "high",
    ),
    CuadCategory.AUDIT_RIGHTS: (
        "Review who may audit, how often and at whose cost.",
        "med",
    ),
    CuadCategory.INSURANCE: (
        "Review the cover required, the limits and who is named insured.",
        "med",
    ),
    CuadCategory.MINIMUM_COMMITMENT: (
        "Review the committed volume or spend and the shortfall consequence.",
        "high",
    ),
}


def _sentence_span(text: str, start: int, end: int) -> Span:
    """Widen a match to its sentence so exceptions and negations stay visible."""
    left = max((text.rfind(c, 0, start) for c in ".!?\n"), default=-1) + 1
    tail = text.find(".", end)
    right = tail + 1 if tail != -1 else len(text)
    while left < len(text) and text[left].isspace():
        left += 1
    return Span(text=text[left:right], start=left, end=right)


class LocalExplorer:
    def branch(
        self, clause: Clause, width: int, focus: str | None = None
    ) -> list[CandidateReading]:
        # The rule screen is flat (no deepening); focus is accepted, not used.
        return [
            CandidateReading(
                reading=_READINGS[category][0],
                diversity_axis=category.value,
                kind="span",
                category=category.value,
            )
            for category in sorted(detect_categories(clause.text))
        ][:width]

    def score(self, clause: Clause, candidate: CandidateReading) -> RatedReading:
        category = CuadCategory(candidate.category)
        bounds = match_bounds(clause.text, category)
        if bounds is None:  # the screen no longer fires: leave it ungrounded
            return RatedReading(likelihood="med", impact=_READINGS[category][1])
        span = _sentence_span(clause.text, *bounds)
        return RatedReading(
            likelihood="med",
            impact=_READINGS[category][1],
            candidate_spans=(span,),
        )
