"""Advisory scoring rubric (pure). Owns ``Level`` so ``models`` can import it
without a cycle. A score is a deterministic estimate for human triage, never a
verdict: ``score = level_to_int(likelihood) * level_to_int(impact)`` in ``[1, 9]``.
"""

from typing import Literal

Level = Literal["low", "med", "high"]

_LEVEL: dict[Level, int] = {"low": 1, "med": 2, "high": 3}


def level_to_int(level: Level) -> int:
    return _LEVEL[level]


def score(likelihood: Level, impact: Level) -> int:
    return _LEVEL[likelihood] * _LEVEL[impact]
