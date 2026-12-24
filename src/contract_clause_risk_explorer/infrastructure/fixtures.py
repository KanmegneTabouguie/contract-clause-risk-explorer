"""Loader for the committed CUAD fixture - a small subset of the Atticus Project
CUAD dataset (CC BY 4.0): real labelled clause excerpts used by the offline
category-detection gate. The full set is not committed; runtime needs only this.
"""

import json
from functools import lru_cache
from importlib import resources

from ..domain.categories import CuadCategory
from ..domain.models import Model


class FixtureClause(Model):
    id: str
    category: CuadCategory
    clause_text: str
    source: str


class GoldClause(Model):
    """A Track-2 case: CUAD clause text + an authored riskier reading and the
    stated criterion for why it is riskier (input and answer are not both
    self-authored - see the gold set's own bias note).
    """

    id: str
    category: CuadCategory
    clause_text: str
    riskier_reading: str
    criterion: str


def _read(name: str) -> dict[str, object]:
    raw = (
        resources.files("contract_clause_risk_explorer")
        .joinpath(f"data/{name}")
        .read_text(encoding="utf-8")
    )
    return dict(json.loads(raw))


@lru_cache(maxsize=1)
def load_cuad_fixture() -> tuple[FixtureClause, ...]:
    payload = _read("cuad_fixture.json")
    return tuple(
        FixtureClause(
            id=item["id"],
            category=CuadCategory(item["category"]),  # strict mode: real enum, not str
            clause_text=item["clause_text"],
            source=item["source"],
        )
        for item in payload["clauses"]  # type: ignore[attr-defined]
    )


@lru_cache(maxsize=1)
def load_gold_set() -> tuple[GoldClause, ...]:
    payload = _read("gold_set.json")
    return tuple(
        GoldClause(
            id=item["id"],
            category=CuadCategory(item["category"]),
            clause_text=item["clause_text"],
            riskier_reading=item["riskier_reading"],
            criterion=item["criterion"],
        )
        for item in payload["clauses"]  # type: ignore[attr-defined]
    )
