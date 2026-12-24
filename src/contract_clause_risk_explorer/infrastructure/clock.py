"""Clock adapters. ``SystemClock`` for real use; ``FixedClock`` makes reports
deterministic in tests and the golden gate.
"""

from datetime import UTC, datetime


class SystemClock:
    def now(self) -> datetime:
        return datetime.now(UTC)


class FixedClock:
    def __init__(self, moment: datetime) -> None:
        self._moment = moment

    def now(self) -> datetime:
        return self._moment
