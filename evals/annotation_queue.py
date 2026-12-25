"""Create + seed a Langfuse annotation queue for human review of the gold-set runs.

The queue is the interactive home for human annotation (click yes/no per trace), as
opposed to pushing scores via the API. Idempotent: reuses the score config and the queue
by name, and only adds run-item traces not already queued - safe to re-run. This is how
you scale the judge calibration beyond the one-off 10-item spot-check.

Online, opt-in (needs Langfuse keys). The pure dedupe logic is unit-tested offline.
"""

from typing import Any

from .experiment import DATASET_NAME

QUEUE_NAME = "clause-risk human review"
SCORE_CONFIG_NAME = "human_found"
DEFAULT_RUN_NAME = "tot-tier-standard-azure"


def new_trace_ids(run_items: Any, existing_object_ids: set[str]) -> list[str]:
    """Trace ids to enqueue: one per dataset item, skipping any already in the queue."""
    queued = set(existing_object_ids)
    seen_items: set[str] = set()
    out: list[str] = []
    for item in run_items:
        item_id = getattr(item, "dataset_item_id", None)
        trace_id = getattr(item, "trace_id", None)
        if not item_id or not trace_id or item_id in seen_items:
            continue
        seen_items.add(item_id)
        if trace_id not in queued:
            out.append(trace_id)
    return out


def _ensure_score_config(api: Any) -> str:
    try:
        for c in api.score_configs.get(limit=100).data:
            if getattr(c, "name", None) == SCORE_CONFIG_NAME:
                return str(c.id)
    except Exception:  # noqa: BLE001, S110 - listing is best-effort; fall through to create
        pass
    cfg = api.score_configs.create(
        name=SCORE_CONFIG_NAME,
        data_type="BOOLEAN",
        description="Human: did the tool surface the riskier reading?",
    )
    return str(cfg.id)


def _ensure_queue(api: Any, score_config_id: str) -> str:
    try:
        for q in api.annotation_queues.list_queues(limit=100).data:
            if getattr(q, "name", None) == QUEUE_NAME:
                return str(q.id)
    except Exception:  # noqa: BLE001, S110 - listing is best-effort; fall through to create
        pass
    queue = api.annotation_queues.create_queue(
        name=QUEUE_NAME,
        score_config_ids=[score_config_id],
        description="Human annotation of ToT runs on the clause-risk gold set (judge calibration).",
    )
    return str(queue.id)


def _existing_object_ids(api: Any, queue_id: str) -> set[str]:
    try:
        items = api.annotation_queues.list_queue_items(queue_id, limit=200).data
        return {str(getattr(i, "object_id", "")) for i in items}
    except Exception:  # noqa: BLE001 - empty/unreadable -> treat as none queued
        return set()


def seed(run_name: str = DEFAULT_RUN_NAME) -> dict[str, Any]:  # pragma: no cover - online
    import os

    from langfuse import Langfuse

    from contract_clause_risk_explorer.infrastructure.settings import Settings

    settings = Settings.from_env()
    lf = Langfuse(
        public_key=settings.langfuse_public_key or os.environ.get("LANGFUSE_PUBLIC_KEY", ""),
        secret_key=settings.langfuse_secret_key or os.environ.get("LANGFUSE_SECRET_KEY", ""),
        host=settings.langfuse_host,
    )
    api = lf.api
    config_id = _ensure_score_config(api)
    queue_id = _ensure_queue(api, config_id)
    run = lf.get_dataset_run(dataset_name=DATASET_NAME, run_name=run_name)
    run_items = getattr(run, "dataset_run_items", None) or getattr(run, "items", [])
    to_add = new_trace_ids(run_items, _existing_object_ids(api, queue_id))
    for trace_id in to_add:
        api.annotation_queues.create_queue_item(
            queue_id=queue_id, object_id=trace_id, object_type="TRACE"
        )
    lf.flush()
    return {"queue_id": queue_id, "score_config_id": config_id, "added": len(to_add)}


if __name__ == "__main__":  # pragma: no cover - online, opt-in
    import os

    result = seed(os.environ.get("QUEUE_RUN_NAME", DEFAULT_RUN_NAME))
    print(result)
