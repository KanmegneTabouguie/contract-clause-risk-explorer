"""In-memory audit (fail-closed). Every emitted report is recorded under its
``report_id``; a ``HumanReview`` can only attach to a report that exists. Durable
retention would swap this adapter for a persistent store. Note: real clause text
may be sensitive (CUAD is public); production use would redact before recording.
"""

from ..domain.models import HumanReview, RiskReport


class InMemoryAudit:
    def __init__(self) -> None:
        self._reports: dict[str, RiskReport] = {}
        self._reviews: dict[str, HumanReview] = {}

    def record(self, report: RiskReport) -> None:
        self._reports[report.report_id] = report

    def record_review(self, review: HumanReview) -> None:
        if review.report_id not in self._reports:
            raise KeyError(f"No recorded report for review {review.report_id!r}")
        self._reviews[review.report_id] = review

    def get(self, report_id: str) -> RiskReport:
        return self._reports[report_id]

    def review_of(self, report_id: str) -> HumanReview | None:
        return self._reviews.get(report_id)
