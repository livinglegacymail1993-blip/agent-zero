from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, TypedDict


def utc_iso_timestamp_ms() -> str:
    """UTC ISO-8601 timestamp with millisecond precision and Z suffix."""
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


# Socket.IO event name for normalized domain realtime payloads (v1).
REALTIME_SOCKET_EVENT_NAME = "realtime_event"

_ALLOWED_ENTITY_TYPES = frozenset({"job", "signal", "module", "pipeline"})
_ALLOWED_LIFECYCLE = frozenset({"created", "queued", "running", "completed", "failed"})
_ALLOWED_PRIORITY = frozenset({"low", "medium", "high", "critical"})

# Map common event-type suffixes to lifecycle_stage when explicit stage is omitted.
_EVENT_SUFFIX_TO_STAGE: dict[str, str] = {
    "created": "created",
    "queued": "queued",
    "running": "running",
    "completed": "completed",
    "failed": "failed",
    "executed": "completed",
    "started": "running",
    "cancelled": "failed",
}


class RealtimeEntityType:
    """Canonical ``entity_type`` values."""

    JOB = "job"
    SIGNAL = "signal"
    MODULE = "module"
    PIPELINE = "pipeline"


class RealtimeLifecycleStage:
    """Canonical ``lifecycle_stage`` values."""

    CREATED = "created"
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class RealtimePriority:
    """Canonical ``priority`` values."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class RealtimeEventType:
    """Domain event ``type`` strings for realtime v1 envelopes."""

    SIGNAL_CREATED = "signal.created"
    JOB_CREATED = "job.created"
    JOB_COMPLETED = "job.completed"
    MODULE_EXECUTED = "module.executed"
    JOB_RETRY_REQUESTED = "job.retry_requested"
    JOB_CANCEL_REQUESTED = "job.cancel_requested"
    MODULE_FORCE_RUN_REQUESTED = "module.force_run_requested"
    PIPELINE_STEP_DECISION = "pipeline.step_decision"
    OPERATOR_INTENT_APPLIED = "operator.intent_applied"
    PIPELINE_EXECUTION_DECISION = "pipeline.execution_decision"


class RealtimeEventSource:
    """Typical ``source`` values for realtime v1 envelopes."""

    EXECUTION_SERVICE = "execution_service"
    OPERATOR = "operator"


class _RealtimeEventCoreV1(TypedDict):
    """Required fields for realtime_event payloads (v1)."""

    id: str
    type: str
    timestamp: str
    source: str
    entity_type: str
    entity_id: str
    lifecycle_stage: str
    parent_id: str | None
    correlation_id: str
    priority: str
    payload: dict[str, Any]


class RealtimeEventEnvelopeV1(_RealtimeEventCoreV1, total=False):
    """Full wire shape including optional ``pipeline_id``."""

    pipeline_id: str


def _infer_lifecycle_stage(event_type: str) -> str:
    if "." not in event_type:
        return RealtimeLifecycleStage.CREATED
    suffix = event_type.rsplit(".", 1)[-1].strip().lower()
    return _EVENT_SUFFIX_TO_STAGE.get(suffix, RealtimeLifecycleStage.CREATED)


def _normalize_correlation_id(
    correlation_id: str | None,
    *,
    pipeline_id: str | None,
) -> str:
    if isinstance(correlation_id, str) and correlation_id.strip():
        return correlation_id.strip()
    if isinstance(pipeline_id, str) and pipeline_id.strip():
        return pipeline_id.strip()
    return str(uuid.uuid4())


def build_realtime_event_envelope(
    *,
    event_type: str,
    source: str,
    entity_type: str,
    entity_id: str,
    payload: dict[str, Any] | None = None,
    pipeline_id: str | None = None,
    event_id: str | None = None,
    timestamp: str | None = None,
    lifecycle_stage: str | None = None,
    parent_id: str | None = None,
    correlation_id: str | None = None,
    priority: str | None = None,
) -> dict[str, Any]:
    """Build a JSON-serializable realtime event envelope (v1).

    Preserves existing top-level keys (``id``, ``type``, ``timestamp``, ``source``,
    ``entity_type``, ``entity_id``, ``payload``, optional ``pipeline_id``) and adds
    ``lifecycle_stage``, ``parent_id`` (JSON null when unset), ``correlation_id``,
    and ``priority`` on every event.
    """
    if not isinstance(event_type, str) or not event_type.strip():
        raise ValueError("event_type must be a non-empty string")
    if not isinstance(source, str) or not source.strip():
        raise ValueError("source must be a non-empty string")
    if not isinstance(entity_type, str) or not entity_type.strip():
        raise ValueError("entity_type must be a non-empty string")
    et_norm = entity_type.strip().lower()
    if et_norm not in _ALLOWED_ENTITY_TYPES:
        raise ValueError(
            f"entity_type must be one of {sorted(_ALLOWED_ENTITY_TYPES)}, got {entity_type!r}"
        )
    eid = str(entity_id).strip() if entity_id is not None else ""
    if not eid:
        raise ValueError("entity_id must be non-empty")

    stage: str
    if lifecycle_stage is not None and str(lifecycle_stage).strip():
        stage = str(lifecycle_stage).strip().lower()
        if stage not in _ALLOWED_LIFECYCLE:
            raise ValueError(
                f"lifecycle_stage must be one of {sorted(_ALLOWED_LIFECYCLE)}, got {lifecycle_stage!r}"
            )
    else:
        stage = _infer_lifecycle_stage(event_type.strip())

    pr: str
    if priority is not None and str(priority).strip():
        pr = str(priority).strip().lower()
        if pr not in _ALLOWED_PRIORITY:
            raise ValueError(
                f"priority must be one of {sorted(_ALLOWED_PRIORITY)}, got {priority!r}"
            )
    else:
        pr = RealtimePriority.MEDIUM

    parent: str | None
    if parent_id is None:
        parent = None
    elif isinstance(parent_id, str) and parent_id.strip():
        parent = parent_id.strip()
    else:
        raise ValueError("parent_id must be null-equivalent or a non-empty string")

    corr = _normalize_correlation_id(correlation_id, pipeline_id=pipeline_id)

    body: dict[str, Any] = {
        "id": (event_id.strip() if isinstance(event_id, str) and event_id.strip() else str(uuid.uuid4())),
        "type": event_type.strip(),
        "timestamp": (
            timestamp.strip()
            if isinstance(timestamp, str) and timestamp.strip()
            else utc_iso_timestamp_ms()
        ),
        "source": source.strip(),
        "entity_type": et_norm,
        "entity_id": eid,
        "lifecycle_stage": stage,
        "parent_id": parent,
        "correlation_id": corr,
        "priority": pr,
        "payload": dict(payload) if isinstance(payload, dict) else {},
    }
    if pipeline_id is not None and isinstance(pipeline_id, str) and pipeline_id.strip():
        body["pipeline_id"] = pipeline_id.strip()
    return body
