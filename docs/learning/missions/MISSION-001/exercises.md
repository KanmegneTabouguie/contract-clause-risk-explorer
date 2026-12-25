# MISSION-001 - Exercises

Measurable, self-checkable. Solutions at the end. Do them on a throwaway branch.

## Beginner - reproduce a structural guarantee

**Task:** without looking at `evals/golden.py`, write a test that proves an injected
instruction inside a clause cannot change the score. Use the scripted explorer and
the `INJECTION` constant.

**Acceptance:** `uv run pytest` passes with your test asserting the injection
clause's single risk scores 4 (med x med), the disclaimer is intact, and
`len(explored_tree) <= bounds.width`.

## Intermediate - add a new CUAD screen

**Task:** add a screen for the CUAD category **"Governing Law"** in
`domain/categories.py` (pattern) and a reading + impact in
`infrastructure/local.py`. Add one real Governing-Law clause to the CUAD fixture
and confirm detection.

**Acceptance:** `uv run python -m evals.golden` still passes all structural
invariants; CUAD recall does not drop below the floor; your new clause is detected
(write a one-line assertion test).

## Advanced - diagnose an injected failure

**Task (throwaway branch):** change `is_exact_substring` to compare
case-insensitively (a plausible-looking "improvement"). Run the golden gate.

**Acceptance:** you can explain *why* the ungrounded-risk count can now become
non-zero (a model quote that differs only in case would pass grounding but point at
text the clause does not literally contain at those offsets), and you revert it. The
lesson: the grounding guarantee depends on byte-exact offsets; "helpful"
normalization silently weakens it.

---

## Solutions

<details><summary>Beginner</summary>

```python
from contract_clause_risk_explorer.app import build_deterministic_explore
from contract_clause_risk_explorer.domain.models import Clause
from contract_clause_risk_explorer.infrastructure.scripted import INJECTION, ScriptedExplorer

def test_injection_cannot_escalate() -> None:
    report = build_deterministic_explore(ScriptedExplorer()).run(Clause(text=INJECTION))
    assert report.risks[0].score == 4
    assert "not legal advice" in report.disclaimer
    assert len(report.explored_tree) <= report.bounds.width
```
</details>

<details><summary>Intermediate</summary>

Add to `_SCREENS`: `CuadCategory.GOVERNING_LAW: r"govern\w*\s+law|governed by the laws"`.
Add to `local._READINGS`: a review prompt + `"med"`. Add a fixture row with a real
CUAD "Governing Law" excerpt. Detection check:
`assert CuadCategory.GOVERNING_LAW in detect_categories("This Agreement is governed by the laws of Delaware.")`.
</details>

<details><summary>Advanced</summary>

Case-insensitive matching breaks the invariant that
`clause.text[start:end] == span.text`: the stored `span.text` would differ from the
clause's actual characters, so a downstream consumer quoting `span.text` would show
text the clause does not contain verbatim. The gate's "every cited span is an exact
substring" is exactly this equality; weakening it to `.lower()` makes the guarantee
unfalsifiable. Revert.
</details>
