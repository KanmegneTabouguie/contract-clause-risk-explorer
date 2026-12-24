"""Diversity metric (pure). Secondary to the dedupe guarantee in ``prune`` - a
logged number, not a gate: the fraction of distinct ``diversity_axis`` values
among surviving branches, in ``[0, 1]``. 1.0 means every survivor explores a
different axis; a low value is a cue that the search collapsed onto one idea.
"""

from .models import Branch


def diversity(tree: tuple[Branch, ...]) -> float:
    survivors = [b for b in tree if b.kept]
    if not survivors:
        return 0.0
    return len({b.diversity_axis for b in survivors}) / len(survivors)
