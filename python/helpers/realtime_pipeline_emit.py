from __future__ import annotations

from typing import Any

from python.helpers.job_creation_service import create_job_for_signal
from python.helpers.pipeline_context import ensure_pipeline_started, next_module_entity_id
from python.helpers.realtime_broadcast import broadcast_realtime_v1
from python.helpers.realtime_event_envelope import (
    RealtimeEntityType,
    RealtimeEventSource,
    RealtimeEventType,
    RealtimeLifecycleStage,
    RealtimePriority,
)
from python.helpers.realtime_registry import REALTIME_BROADCAST_NAMESPACE, get_websocket_manager

from agent import LoopData


async def emit_signal_and_job_created(
    loop_data: LoopData, *, context_id: str | None = None
) -> None:
    """Start pipeline ids, emit ``signal.created`` and ``job.created`` with shared correlation."""
    manager = get_websocket_manager()
    if manager is None:
        return

    correlation_id, signal_id = ensure_pipeline_started(loop_data)
    job_id = create_job_for_signal(loop_data)

    signal_payload: dict[str, Any] = {}
    if context_id:
        signal_payload["context"] = context_id

    await broadcast_realtime_v1(
        manager,
        namespace=REALTIME_BROADCAST_NAMESPACE,
        event_type=RealtimeEventType.SIGNAL_CREATED,
        source=RealtimeEventSource.EXECUTION_SERVICE,
        entity_type=RealtimeEntityType.SIGNAL,
        entity_id=signal_id,
        payload=signal_payload,
        pipeline_id=correlation_id,
        correlation_id=correlation_id,
        parent_id=None,
        lifecycle_stage=RealtimeLifecycleStage.CREATED,
        priority=RealtimePriority.MEDIUM,
    )

    await broadcast_realtime_v1(
        manager,
        namespace=REALTIME_BROADCAST_NAMESPACE,
        event_type=RealtimeEventType.JOB_CREATED,
        source=RealtimeEventSource.EXECUTION_SERVICE,
        entity_type=RealtimeEntityType.JOB,
        entity_id=job_id,
        payload={},
        pipeline_id=correlation_id,
        correlation_id=correlation_id,
        parent_id=signal_id,
        lifecycle_stage=RealtimeLifecycleStage.CREATED,
        priority=RealtimePriority.MEDIUM,
    )


async def emit_module_executed(
    loop_data: LoopData,
    *,
    tool_name: str,
    payload: dict[str, Any] | None = None,
) -> None:
    """Emit ``module.executed`` for a tool run; parent is the job, same correlation as signal/job."""
    manager = get_websocket_manager()
    if manager is None:
        return
    if not loop_data.pipeline_correlation_id or not loop_data.pipeline_job_id:
        return

    correlation_id = loop_data.pipeline_correlation_id
    job_id = loop_data.pipeline_job_id
    module_entity_id = next_module_entity_id(loop_data)

    pl: dict[str, Any] = {"tool_name": tool_name}
    if payload:
        pl.update(payload)

    await broadcast_realtime_v1(
        manager,
        namespace=REALTIME_BROADCAST_NAMESPACE,
        event_type=RealtimeEventType.MODULE_EXECUTED,
        source=RealtimeEventSource.EXECUTION_SERVICE,
        entity_type=RealtimeEntityType.MODULE,
        entity_id=module_entity_id,
        payload=pl,
        pipeline_id=correlation_id,
        correlation_id=correlation_id,
        parent_id=job_id,
        lifecycle_stage=RealtimeLifecycleStage.COMPLETED,
        priority=RealtimePriority.MEDIUM,
    )


async def emit_job_completed(loop_data: LoopData, *, failed: bool = False) -> None:
    manager = get_websocket_manager()
    if manager is None:
        return
    if not loop_data.pipeline_correlation_id or not loop_data.pipeline_job_id:
        return

    correlation_id = loop_data.pipeline_correlation_id
    signal_id = loop_data.pipeline_signal_id
    job_id = loop_data.pipeline_job_id
    if not signal_id:
        return

    stage = RealtimeLifecycleStage.FAILED if failed else RealtimeLifecycleStage.COMPLETED
    await broadcast_realtime_v1(
        manager,
        namespace=REALTIME_BROADCAST_NAMESPACE,
        event_type=RealtimeEventType.JOB_COMPLETED,
        source=RealtimeEventSource.EXECUTION_SERVICE,
        entity_type=RealtimeEntityType.JOB,
        entity_id=job_id,
        payload={},
        pipeline_id=correlation_id,
        correlation_id=correlation_id,
        parent_id=signal_id,
        lifecycle_stage=stage,
        priority=RealtimePriority.MEDIUM,
    )
