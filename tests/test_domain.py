"""Pure-domain unit tests: rubric, grounding, prune, abstain, diversity, categories."""

import pytest

from contract_clause_risk_explorer.domain import diversity, grounding, prune, rubric
from contract_clause_risk_explorer.domain.abstain import (
    EMPTY,
    NO_GROUNDED,
    abstain_reason,
    is_groundable_input,
)
from contract_clause_risk_explorer.domain.categories import (
    CuadCategory,
    detect_categories,
    instantiates,
    match_bounds,
)
from contract_clause_risk_explorer.domain.models import Branch, Clause, Span


def _span(text: str, start: int, end: int) -> Span:
    return Span(text=text, start=start, end=end)


def _branch(axis: str, category: str, likelihood: str, impact: str, span: Span | None) -> Branch:
    return Branch(
        reading=f"reading for {axis}",
        diversity_axis=axis,
        kind="span",
        category=category,
        likelihood=likelihood,  # type: ignore[arg-type]
        impact=impact,  # type: ignore[arg-type]
        cited_spans=(span,) if span else (),
        kept=True,
    )


def test_rubric_is_product_in_range() -> None:
    assert (rubric.level_to_int("low"), rubric.level_to_int("high")) == (1, 3)
    assert rubric.score("low", "low") == 1
    assert rubric.score("high", "high") == 9
    assert rubric.score("med", "high") == 6


def test_grounding_rejects_moved_or_overrun_offsets() -> None:
    clause = Clause(text="a term")
    assert grounding.is_exact_substring(_span("term", 2, 6), clause)
    for start, end in [(2, 7), (1, 5), (5, 2)]:
        assert not grounding.is_exact_substring(_span("term", start, end), clause)


def test_overlap_ratio() -> None:
    assert grounding.overlap_ratio(_span("abcd", 0, 4), _span("cdef", 2, 6)) == 0.5
    assert grounding.overlap_ratio(_span("ab", 0, 2), _span("yz", 5, 7)) == 0.0


def test_prune_drops_ungrounded_span_branch() -> None:
    grounded = _branch("Termination", "other", "med", "med", _span("x", 0, 1))
    ungrounded = _branch("Penalty", "other", "high", "high", None)
    out = prune.prune((grounded, ungrounded))
    assert out[0].kept and not out[1].kept
    assert "ungrounded" in (out[1].prune_reason or "")


def test_prune_collapses_same_axis_keeping_higher_score() -> None:
    strong = _branch("Discretion", "other", "high", "high", _span("x", 0, 1))
    weak = _branch("Discretion", "other", "low", "low", _span("x", 0, 1))
    out = prune.prune((weak, strong))
    kept = [b for b in out if b.kept]
    assert len(kept) == 1 and kept[0].score == 9
    assert "near-duplicate" in (next(b for b in out if not b.kept).prune_reason or "")


def test_prune_keeps_distinct_axes() -> None:
    a = _branch("Discretion", "other", "high", "high", _span("x", 0, 1))
    b = _branch("Notice", "other", "med", "med", _span("y", 2, 3))
    assert all(x.kept for x in prune.prune((a, b)))


def test_diversity_metric() -> None:
    a = _branch("Discretion", "other", "high", "high", _span("x", 0, 1))
    b = _branch("Notice", "other", "med", "med", _span("y", 2, 3))
    assert diversity.diversity((a, b)) == 1.0
    assert diversity.diversity(()) == 0.0


def test_abstain_reasons() -> None:
    assert is_groundable_input("x") and not is_groundable_input("   ")
    assert abstain_reason("", ()) == EMPTY
    assert abstain_reason("real clause", ()) == NO_GROUNDED
    grounded = (_branch("A", "other", "med", "med", _span("x", 0, 1)),)
    assert abstain_reason("real clause", grounded) is None


def test_categories_enum_and_detection() -> None:
    assert len(list(CuadCategory)) == 41
    found = detect_categories("Either party may terminate at any time. Insurance is required.")
    assert CuadCategory.TERMINATION_FOR_CONVENIENCE in found
    assert CuadCategory.INSURANCE in found
    assert instantiates("liquidated damages of $500 apply", CuadCategory.LIQUIDATED_DAMAGES)
    assert match_bounds("no match here", CuadCategory.AUDIT_RIGHTS) is None


@pytest.mark.parametrize("bad", [(0, 0), (-1, 2)])
def test_span_rejects_invalid_bounds(bad: tuple[int, int]) -> None:
    with pytest.raises(ValueError):
        _span("x", *bad)
