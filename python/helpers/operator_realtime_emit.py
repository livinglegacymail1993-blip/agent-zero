from __future__ import annotations

import uuid
from typing import Any

from python.helpers.realtime_broadcast import broadcast_realtime_v1
from python.helpers.realtime_event_envelope import (
    RealtimeEntityType,
    RealtimeEventSource,
    RealtimeEventType,
    RealtimeLifecycleStage,
    RealtimePriority,
)
from python.helpers.realtime_registry import REALTIME_BROADCAST_NAMESPACE, get_websocket_manager


async def _emit(
    *,
    event_type: str,
    entity_type: str,
    entity_id: str,
    correlation_id: str,
    pipeline_id: str | None,
    parent_id: str | None,
    lifecycle_stage: str,
    payload: dict[str, Any],
) -> None:
    manager = get_websocket_manager()
    if manager is None:
        return
    await broadcast_realtime_v1(
        manager,
        namespace=REALTIME_BROADCAST_NAMESPACE,
        event_type=event_type,
        source=RealtimeEventSource.OPERATOR,
        entity_type=entity_type,
        entity_id=entity_id,
        payload=payload,
        pipeline_id=pipeline_id or correlation_id,
        correlation_id=correlation_id,
        parent_id=parent_id,
        lifecycle_stage=lifecycle_stage,
        priority=RealtimePriority.HIGH,
    )


async def emit_job_retry_requested(
    *,
    correlation_id: str,
    job_id: str,
    signal_id: str | None,
    context_id: str | None = None,
) -> None:
    pl: dict[str, Any] = {"action": "retry"}
    if context_id:
        pl["context"] = context_id
    await _emit(
        event_type=RealtimeEventType.JOB_RETRY_REQUESTED,
        entity_type=RealtimeEntityType.JOB,
        entity_id=job_id,
        correlation_id=correlation_id,
        pipeline_id=correlation_id,
        parent_id=signal_id,
        lifecycle_stage=RealtimeLifecycleStage.QUEUED,
        payload=pl,
    )


async def emit_job_cancel_requested(
    *,
    correlation_id: str,
    job_id: str,
    signal_id: str | None,
    context_id: str | None = None,
) -> None:
    pl: dict[str, Any] = {"action": "cancel"}
    if context_id:
        pl["context"] = context_id
    await _emit(
        event_type=RealtimeEventType.JOB_CANCEL_REQUESTED,
        entity_type=RealtimeEntityType.JOB,
        entity_id=job_id,
        correlation_id=correlation_id,
        pipeline_id=correlation_id,
        parent_id=signal_id,
        lifecycle_stage=RealtimeLifecycleStage.RUNNING,
        payload=pl,
    )


async def emit_module_force_run_requested(
    *,
    correlation_id: str,
    job_id: str,
    tool_name: str | None,
    signal_id: str | None,
    context_id: str | None = None,
) -> None:
    module_entity = f"force:{job_id}:{uuid.uuid4()}"
    pl: dict[str, Any] = {"action": "force_run", "tool_name": tool_name or ""}
    if context_id:
        pl["context"] = context_id
    await _emit(
        event_type=RealtimeEventType.MODULE_FORCE_RUN_REQUESTED,
        entity_type=RealtimeEntityType.MODULE,
        entity_id=module_entity,
        correlation_id=correlation_id,
        pipeline_id=correlation_id,
        parent_id=job_id,
        lifecycle_stage=RealtimeLifecycleStage.RUNNING,
        payload=pl,
    )


async def emit_pipeline_execution_decision(
    *,
    correlation_id: str,
    current_stage: str,
    resolved_action: str,
    reason: str,
    signal_id: str | None = None,
    extra: dict[str, Any] | None = None,
) -> None:
    """Emit how the execution layer resolved operator control for the current pipeline stage."""
    manager = get_websocket_manager()
    if manager is None:
        return
    payload: dict[str, Any] = {
        "current_stage": current_stage,
        "resolved_action": resolved_action,
        "reason": reason,
    }
    if extra:
        payload["extra"] = extra
    await broadcast_realtime_v1(
        manager,
        namespace=REALTIME_BROADCAST_NAMESPACE,
        event_type=RealtimeEventType.PIPELINE_EXECUTION_DECISION,
        source=RealtimeEventSource.EXECUTION_SERVICE,
        entity_type=RealtimeEntityType.PIPELINE,
        entity_id=correlation_id,
        payload=payload,
        pipeline_id=correlation_id,
        correlation_id=correlation_id,
        parent_id=signal_id,
        lifecycle_stage=RealtimeLifecycleStage.RUNNING,
        priority=RealtimePriority.MEDIUM,
    )


async def emit_operator_intent_applied(
    *,
    correlation_id: str,
    applied_intent_type: str,
    resolved_action: str,
    current_stage: str,
    last_stage_result: Any,
    target_stage: str | None,
    signal_id: str | None = None,
) -> None:
    payload: dict[str, Any] = {
        "applied_intent": applied_intent_type,
        "resolved_action": resolved_action,
        "current_stage": current_stage,
        "target_stage": target_stage,
    }
    if last_stage_result is not None:
        if isinstance(last_stage_result, (dict, list, str, int, float, bool)):
            payload["last_stage_result"] = last_stage_result
        else:
            payload["last_stage_result"] = str(last_stage_result)
    await _emit(
        event_type=RealtimeEventType.OPERATOR_INTENT_APPLIED,
        entity_type=RealtimeEntityType.PIPELINE,
        entity_id=correlation_id,
        correlation_id=correlation_id,
        pipeline_id=correlation_id,
        parent_id=signal_id,
        lifecycle_stage=RealtimeLifecycleStage.RUNNING,
        payload=payload,
    )


async def emit_pipeline_step_decision(
    *,
    correlation_id: str,
    step_id: str,
    decision: str,
    signal_id: str | None,
    context_id: str | None = None,
) -> None:
    dec = decision.strip().lower()
    lifecycle = RealtimeLifecycleStage.FAILED if dec == "reject" else RealtimeLifecycleStage.COMPLETED
    pl: dict[str, Any] = {"step_id": step_id, "decision": dec}
    if context_id:
        pl["context"] = context_id
    await _emit(
        event_type=RealtimeEventType.PIPELINE_STEP_DECISION,
        entity_type=RealtimeEntityType.PIPELINE,
        entity_id=step_id,
        correlation_id=correlation_id,
        pipeline_id=correlation_id,
        parent_id=signal_id,
        lifecycle_stage=lifecycle,
        payload=pl,
    )
