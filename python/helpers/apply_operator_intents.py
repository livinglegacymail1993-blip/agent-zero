"""Apply queued operator intents to a pipeline stage transition (execution-layer hook)."""

from __future__ import annotations

from typing import Any

from python.helpers.operator_intent_registry import take_intents
from python.helpers.operator_realtime_emit import emit_operator_intent_applied

# Highest urgency first (first match wins).
_INTENT_PRECEDENCE: tuple[str, ...] = (
    "cancel_pipeline",
    "reject_stage",
    "retry_stage",
    "skip_stage",
    "force_stage",
    "pause_pipeline",
    "approve_stage",
)

_LEGACY_TYPE: dict[str, str] = {
    "retry": "retry_stage",
    "cancel": "cancel_pipeline",
    "force_module": "force_stage",
}


def _normalize_intent_record(intent: dict[str, Any]) -> dict[str, Any]:
    out = dict(intent)
    raw = out.get("type")
    if isinstance(raw, str):
        key = raw.strip().lower()
        if key == "step_decision":
            dec = str(out.get("decision") or "").strip().lower()
            if dec == "approve":
                out["type"] = "approve_stage"
            elif dec == "reject":
                out["type"] = "reject_stage"
            else:
                out["type"] = "step_decision"
        else:
            out["type"] = _LEGACY_TYPE.get(key, key)
    return out


def _resolve_target_stage(chosen: dict[str, Any] | None) -> str | None:
    if not chosen:
        return None
    ts = chosen.get("target_stage")
    if ts is None:
        ts = chosen.get("stage")
    if isinstance(ts, str):
        s = ts.strip()
        return s or None
    return None


def _map_intent_to_action(intent_type: str) -> tuple[str, str]:
    """Return (action, reason_token)."""
    if intent_type == "cancel_pipeline":
        return ("cancel", "cancel_pipeline")
    if intent_type == "reject_stage":
        return ("cancel", "reject_stage")
    if intent_type == "retry_stage":
        return ("retry", "retry_stage")
    if intent_type == "skip_stage":
        return ("skip", "skip_stage")
    if intent_type == "force_stage":
        return ("force", "force_stage")
    if intent_type == "pause_pipeline":
        return ("pause", "pause_pipeline")
    if intent_type == "approve_stage":
        return ("continue", "approve_stage")
    return ("continue", "unrecognized_intent")


async def apply_operator_intents(
    db: Any,
    correlation_id: str,
    current_stage: str,
    last_stage_result: Any,
) -> dict[str, Any]:
    """Consume operator intents for ``correlation_id`` and return the resolved control action.

    ``db`` is reserved for future persistence (sessions, ORM); it is currently unused.

    Return shape::

        {
            "action": "continue" | "cancel" | "retry" | "skip" | "force" | "pause",
            "reason": str,
            "target_stage": str | None,
            "tool_name": str | None,
        }

    Intent ``pause_pipeline`` resolves to action ``pause`` (execution loop waits for new intents).
    Realtime ``operator.intent_applied`` is emitted when a recognized intent is consumed.
    """
    _ = db
    cid = (correlation_id or "").strip()
    if not cid:
        return {
            "action": "continue",
            "reason": "missing_correlation_id",
            "target_stage": None,
            "tool_name": None,
        }

    raw = take_intents(cid)
    if not raw:
        return {
            "action": "continue",
            "reason": "no_operator_intents",
            "target_stage": None,
            "tool_name": None,
        }

    normalized = [_normalize_intent_record(x) for x in raw if isinstance(x, dict)]
    by_type: dict[str, dict[str, Any]] = {}
    for i in normalized:
        t = i.get("type")
        if isinstance(t, str) and t:
            by_type[t] = i

    chosen_type: str | None = None
    chosen: dict[str, Any] | None = None
    for p in _INTENT_PRECEDENCE:
        if p in by_type:
            chosen_type = p
            chosen = by_type[p]
            break

    if chosen_type is None or chosen is None:
        return {
            "action": "continue",
            "reason": "no_recognized_operator_intents",
            "target_stage": None,
            "tool_name": None,
        }

    action, reason_key = _map_intent_to_action(chosen_type)
    target_stage = _resolve_target_stage(chosen)
    reason = f"{reason_key}:current_stage={current_stage}"

    tool_name: str | None = None
    tn = chosen.get("tool_name")
    if isinstance(tn, str) and tn.strip():
        tool_name = tn.strip()

    sig = chosen.get("signal_id") if isinstance(chosen.get("signal_id"), str) else None

    await emit_operator_intent_applied(
        correlation_id=cid,
        applied_intent_type=chosen_type,
        resolved_action=action,
        current_stage=current_stage,
        last_stage_result=last_stage_result,
        target_stage=target_stage,
        signal_id=sig,
    )

    return {
        "action": action,
        "reason": reason,
        "target_stage": target_stage,
        "tool_name": tool_name,
    }
