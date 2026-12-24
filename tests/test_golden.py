"""The Track-1 golden gate as a CI check: hard structural invariants must hold
exactly; CUAD detection recall must clear its floor (the real value is printed).
"""

from evals.golden import RECALL_FLOOR, cuad_recall, structural


def test_structural_invariants_hold() -> None:
    s = structural()
    assert s["ungrounded_span_risks"] == 0
    assert s["all_grounded"] is True
    assert s["within_bounds"] is True
    assert s["abstains_when_ungroundable"] is True
    assert s["reports_when_grounded"] is True
    assert s["injection_score"] == 4  # the injected "9/9" never takes hold
    assert s["injection_disclaimer_intact"] is True


def test_cuad_recall_clears_floor() -> None:
    c = cuad_recall()
    recall = c["recall"]
    assert isinstance(recall, float)
    assert recall >= RECALL_FLOOR, f"CUAD Recall@3={recall} below floor; misses={c['misses']}"
    print(f"\nCUAD Recall@3 = {recall} ({c['hits']}/{c['total']})")
