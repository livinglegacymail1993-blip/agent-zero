from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, TypedDict


def utc_iso_timestamp_ms() -> str:
    """UTC ISO-8601 timestamp with millisecond precision and Z suffix."""
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


# Socket.IO event name for normalized domain realtime payloads (v1).
REALTIME_SOCKET_EVENT_NAME = "realtime_event"


class RealtimeEventType:
    """Domain event ``type`` strings for realtime v1 envelopes."""

    SIGNAL_CREATED = "signal.created"
    JOB_CREATED = "job.created"
    JOB_COMPLETED = "job.completed"
    MODULE_EXECUTED = "module.executed"


class RealtimeEventSource:
    """Typical ``source`` values for realtime v1 envelopes."""

    EXECUTION_SERVICE = "execution_service"


class _RealtimeEventCoreV1(TypedDict):
    """Required fields for realtime_event payloads (v1)."""

    id: str
    type: str
    timestamp: str
    source: str
    entity_type: str
    entity_id: str
    payload: dict[str, Any]


class RealtimeEventEnvelopeV1(_RealtimeEventCoreV1, total=False):
    """Full wire shape including optional ``pipeline_id``."""

    pipeline_id: str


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
) -> dict[str, Any]:
    """Build a JSON-serializable realtime event envelope (v1).

    All connected clients receive the same top-level keys; optional ``pipeline_id``
    is omitted when not provided.
    """
    if not isinstance(event_type, str) or not event_type.strip():
        raise ValueError("event_type must be a non-empty string")
    if not isinstance(source, str) or not source.strip():
        raise ValueError("source must be a non-empty string")
    if not isinstance(entity_type, str) or not entity_type.strip():
        raise ValueError("entity_type must be a non-empty string")
    eid = str(entity_id).strip() if entity_id is not None else ""
    if not eid:
        raise ValueError("entity_id must be non-empty")

    body: dict[str, Any] = {
        "id": (event_id.strip() if isinstance(event_id, str) and event_id.strip() else str(uuid.uuid4())),
        "type": event_type.strip(),
        "timestamp": (
            timestamp.strip()
            if isinstance(timestamp, str) and timestamp.strip()
            else utc_iso_timestamp_ms()
        ),
        "source": source.strip(),
        "entity_type": entity_type.strip(),
        "entity_id": eid,
        "payload": dict(payload) if isinstance(payload, dict) else {},
    }
    if pipeline_id is not None and isinstance(pipeline_id, str) and pipeline_id.strip():
        body["pipeline_id"] = pipeline_id.strip()
    return body
