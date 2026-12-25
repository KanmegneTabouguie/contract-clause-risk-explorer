"""The annotation-queue dedupe logic, offline (no Langfuse)."""

from types import SimpleNamespace

from evals.annotation_queue import new_trace_ids


def _item(dataset_item_id: str, trace_id: str) -> SimpleNamespace:
    return SimpleNamespace(dataset_item_id=dataset_item_id, trace_id=trace_id)


def test_one_trace_per_dataset_item() -> None:
    items = [_item("g1", "t1"), _item("g1", "t1b"), _item("g2", "t2")]
    assert new_trace_ids(items, set()) == ["t1", "t2"]  # g1 deduped to its first trace


def test_skips_already_queued_traces() -> None:
    items = [_item("g1", "t1"), _item("g2", "t2")]
    assert new_trace_ids(items, {"t1"}) == ["t2"]


def test_ignores_items_missing_ids() -> None:
    items = [_item("g1", "t1"), SimpleNamespace(dataset_item_id=None, trace_id="x"),
             SimpleNamespace(dataset_item_id="g2", trace_id=None)]
    assert new_trace_ids(items, set()) == ["t1"]
