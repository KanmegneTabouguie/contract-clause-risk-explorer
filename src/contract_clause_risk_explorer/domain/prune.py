"""Prune (pure, Specification-style). Two composable rules decide which branches
survive: drop the ungrounded, then collapse near-duplicates (the deterministic
*diversity* guarantee - redundant readings never pad the report), keeping the
higher-scoring of each duplicate cluster.

Every branch is returned in its original order (nothing is silently dropped); a
pruned branch carries ``kept=False`` and a ``prune_reason`` so the explored tree
stays auditable.
"""

import re

from .grounding import overlap_ratio
from .models import Branch

_SPAN_OVERLAP = 0.5
_READING_JACCARD = 0.6


def _tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z]+", text.lower()))


def _reading_similar(a: Branch, b: Branch) -> bool:
    ta, tb = _tokens(a.reading), _tokens(b.reading)
    if not ta or not tb:
        return False
    return len(ta & tb) / len(ta | tb) >= _READING_JACCARD


def _spans_similar(a: Branch, b: Branch) -> bool:
    return any(
        overlap_ratio(sa, sb) >= _SPAN_OVERLAP
        for sa in a.cited_spans
        for sb in b.cited_spans
    )


def _duplicate(a: Branch, b: Branch) -> bool:
    """Same axis, or readings that paraphrase while citing overlapping text."""
    if a.category == b.category and a.diversity_axis == b.diversity_axis:
        return True
    return _reading_similar(a, b) and _spans_similar(a, b)


def _dup_reason(winner: Branch) -> str:
    return f"near-duplicate of a higher-scoring reading ({winner.diversity_axis})"


def prune(branches: tuple[Branch, ...]) -> tuple[Branch, ...]:
    ungrounded = {
        i for i, b in enumerate(branches) if b.kind == "span" and not b.cited_spans
    }
    grounded = [i for i in range(len(branches)) if i not in ungrounded]

    survivors: list[int] = []
    duplicate_of: dict[int, int] = {}
    # Highest score first (stable on original index) so the cluster winner is
    # seen before its paraphrases.
    for i in sorted(grounded, key=lambda i: (-branches[i].score, i)):
        winner = next(
            (s for s in survivors if _duplicate(branches[s], branches[i])), None
        )
        if winner is None:
            survivors.append(i)
        else:
            duplicate_of[i] = winner

    kept = set(survivors)
    out: list[Branch] = []
    for i, branch in enumerate(branches):
        if i in ungrounded:
            reason: str | None = "ungrounded: no verified citation"
            keep = False
        elif i in kept:
            reason, keep = None, True
        else:
            reason, keep = _dup_reason(branches[duplicate_of[i]]), False
        out.append(branch.model_copy(update={"kept": keep, "prune_reason": reason}))
    return tuple(out)
