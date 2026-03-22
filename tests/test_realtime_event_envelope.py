import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from python.helpers.realtime_event_envelope import (  # noqa: E402
    RealtimeEventSource,
    RealtimeEventType,
    RealtimeLifecycleStage,
    RealtimePriority,
    build_realtime_event_envelope,
)


def test_build_realtime_event_envelope_shape() -> None:
    env = build_realtime_event_envelope(
        event_type=RealtimeEventType.JOB_COMPLETED,
        source=RealtimeEventSource.EXECUTION_SERVICE,
        entity_type="job",
        entity_id="123",
        payload={"status": "ok"},
        pipeline_id="pipe-1",
    )
    assert env["type"] == "job.completed"
    assert env["source"] == "execution_service"
    assert env["entity_type"] == "job"
    assert env["entity_id"] == "123"
    assert env["payload"] == {"status": "ok"}
    assert env["pipeline_id"] == "pipe-1"
    assert env["lifecycle_stage"] == RealtimeLifecycleStage.COMPLETED
    assert env["correlation_id"] == "pipe-1"
    assert env["priority"] == RealtimePriority.MEDIUM
    assert env["parent_id"] is None
    assert len(env["id"]) > 0
    assert "T" in env["timestamp"] or env["timestamp"].endswith("Z")


def test_build_realtime_event_envelope_omits_empty_pipeline() -> None:
    env = build_realtime_event_envelope(
        event_type="signal.created",
        source="execution_service",
        entity_type="signal",
        entity_id="s1",
        payload={},
        pipeline_id=None,
    )
    assert "pipeline_id" not in env
    assert env["lifecycle_stage"] == "created"
    assert len(env["correlation_id"]) > 0


def test_build_realtime_event_envelope_explicit_overrides() -> None:
    env = build_realtime_event_envelope(
        event_type=RealtimeEventType.JOB_CREATED,
        source=RealtimeEventSource.EXECUTION_SERVICE,
        entity_type="job",
        entity_id="j1",
        payload={},
        lifecycle_stage=RealtimeLifecycleStage.QUEUED,
        parent_id="parent-99",
        correlation_id="corr-abc",
        priority=RealtimePriority.HIGH,
    )
    assert env["lifecycle_stage"] == "queued"
    assert env["parent_id"] == "parent-99"
    assert env["correlation_id"] == "corr-abc"
    assert env["priority"] == "high"


def test_build_realtime_event_envelope_rejects_empty_entity() -> None:
    with pytest.raises(ValueError):
        build_realtime_event_envelope(
            event_type="x",
            source="s",
            entity_type="job",
            entity_id="   ",
            payload={},
        )


def test_build_realtime_event_envelope_rejects_bad_entity_type() -> None:
    with pytest.raises(ValueError):
        build_realtime_event_envelope(
            event_type="job.created",
            source="execution_service",
            entity_type="task",
            entity_id="1",
            payload={},
        )
