"""Grounding (pure): a cited span is trusted only if its offsets land on the
exact submitted text. This is the structural guarantee behind "no ungrounded
risk" - the model never gets to assert a quote the code cannot reproduce.
"""

from .models import Clause, Span


def is_exact_substring(span: Span, clause: Clause) -> bool:
    return (
        0 <= span.start < span.end <= len(clause.text)
        and bool(span.text.strip())
        and clause.text[span.start : span.end] == span.text
    )


def overlap_chars(a: Span, b: Span) -> int:
    """Length of the character-offset intersection of two spans (0 if disjoint)."""
    return max(0, min(a.end, b.end) - max(a.start, b.start))


def overlap_ratio(a: Span, b: Span) -> float:
    """Intersection over the shorter span, in ``[0, 1]`` - a symmetric closeness."""
    shorter = min(a.end - a.start, b.end - b.start)
    return overlap_chars(a, b) / shorter if shorter else 0.0
