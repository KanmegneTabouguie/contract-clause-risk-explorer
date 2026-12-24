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


@lru_cache(maxsize=1)
def load_cuad_fixture() -> tuple[FixtureClause, ...]:
    raw = (
        resources.files("contract_clause_risk_explorer")
        .joinpath("data/cuad_fixture.json")
        .read_text(encoding="utf-8")
    )
    payload = json.loads(raw)
    return tuple(
        FixtureClause(
            id=item["id"],
            category=CuadCategory(item["category"]),  # strict mode: real enum, not str
            clause_text=item["clause_text"],
            source=item["source"],
        )
        for item in payload["clauses"]
    )
