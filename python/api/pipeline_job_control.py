from __future__ import annotations

from typing import Any

from python.helpers.api import ApiHandler, Request, Response
from python.helpers.operator_intent_registry import record_intent
from python.helpers.operator_realtime_emit import (
    emit_job_cancel_requested,
    emit_job_retry_requested,
    emit_module_force_run_requested,
    emit_pipeline_step_decision,
)
from python.helpers.print_style import PrintStyle


class PipelineJobControl(ApiHandler):
    """Operator actions for pipelines/jobs; each action records intent and emits realtime v1 events."""

    @classmethod
    def get_methods(cls) -> list[str]:
        return ["POST"]

    async def process(self, input: dict, request: Request) -> dict[str, Any] | Response:
        action = (input.get("action") or "").strip().lower()
        correlation_id = (input.get("correlation_id") or "").strip()
        job_id = (input.get("job_id") or "").strip()
        signal_id = (input.get("signal_id") or "").strip() or None
        context_id = (input.get("context_id") or "").strip() or None
        tool_name = input.get("tool_name")
        step_id = (input.get("step_id") or "").strip()
        decision = (input.get("decision") or "").strip().lower()

        if not correlation_id:
            return Response('{"error":"correlation_id is required"}', status=400, mimetype="application/json")

        if action not in (
            "retry",
            "cancel",
            "force_module",
            "step_decision",
        ):
            return Response(
                '{"error":"invalid action; use retry|cancel|force_module|step_decision"}',
                status=400,
                mimetype="application/json",
            )

        try:
            if action == "retry":
                if not job_id:
                    return Response('{"error":"job_id is required for retry"}', status=400, mimetype="application/json")
                record_intent(
                    correlation_id,
                    {"type": "retry", "job_id": job_id, "context_id": context_id},
                )
                await emit_job_retry_requested(
                    correlation_id=correlation_id,
                    job_id=job_id,
                    signal_id=signal_id,
                    context_id=context_id,
                )
            elif action == "cancel":
                if not job_id:
                    return Response('{"error":"job_id is required for cancel"}', status=400, mimetype="application/json")
                record_intent(
                    correlation_id,
                    {"type": "cancel", "job_id": job_id, "context_id": context_id},
                )
                await emit_job_cancel_requested(
                    correlation_id=correlation_id,
                    job_id=job_id,
                    signal_id=signal_id,
                    context_id=context_id,
                )
            elif action == "force_module":
                if not job_id:
                    return Response(
                        '{"error":"job_id is required for force_module"}',
                        status=400,
                        mimetype="application/json",
                    )
                tn = tool_name.strip() if isinstance(tool_name, str) else ""
                record_intent(
                    correlation_id,
                    {
                        "type": "force_module",
                        "job_id": job_id,
                        "tool_name": tn,
                        "context_id": context_id,
                    },
                )
                await emit_module_force_run_requested(
                    correlation_id=correlation_id,
                    job_id=job_id,
                    tool_name=tn or None,
                    signal_id=signal_id,
                    context_id=context_id,
                )
            elif action == "step_decision":
                if not step_id:
                    return Response(
                        '{"error":"step_id is required for step_decision"}',
                        status=400,
                        mimetype="application/json",
                    )
                if decision not in ("approve", "reject"):
                    return Response(
                        '{"error":"decision must be approve or reject"}',
                        status=400,
                        mimetype="application/json",
                    )
                record_intent(
                    correlation_id,
                    {
                        "type": "step_decision",
                        "step_id": step_id,
                        "decision": decision,
                        "context_id": context_id,
                    },
                )
                await emit_pipeline_step_decision(
                    correlation_id=correlation_id,
                    step_id=step_id,
                    decision=decision,
                    signal_id=signal_id,
                    context_id=context_id,
                )

            PrintStyle.standard(f"PipelineJobControl {action} correlation={correlation_id}")
            return {"ok": True, "action": action, "correlation_id": correlation_id}
        except Exception as exc:
            PrintStyle.error(f"pipeline_job_control error: {exc}")
            return Response(
                '{"error":"operator action failed"}',
                status=500,
                mimetype="application/json",
            )
