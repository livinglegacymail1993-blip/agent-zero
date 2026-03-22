import asyncio
import sys
from pathlib import Path
from unittest.mock import AsyncMock, patch

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from python.helpers.apply_operator_intents import apply_operator_intents  # noqa: E402
from python.helpers.operator_intent_registry import record_intent, take_intents  # noqa: E402


def _run(coro):
    return asyncio.run(coro)


@patch("python.helpers.apply_operator_intents.emit_operator_intent_applied", new_callable=AsyncMock)
def test_apply_missing_correlation_no_emit(mock_emit: AsyncMock) -> None:
    out = _run(apply_operator_intents(None, "", "s1", None))
    assert out["action"] == "continue"
    assert out["reason"] == "missing_correlation_id"
    assert out.get("tool_name") is None
    mock_emit.assert_not_called()


@patch("python.helpers.apply_operator_intents.emit_operator_intent_applied", new_callable=AsyncMock)
def test_apply_no_intents(mock_emit: AsyncMock) -> None:
    out = _run(apply_operator_intents(None, "cid-1", "stage_a", {}))
    assert out["action"] == "continue"
    assert out["reason"] == "no_operator_intents"
    mock_emit.assert_not_called()


@patch("python.helpers.apply_operator_intents.emit_operator_intent_applied", new_callable=AsyncMock)
def test_cancel_pipeline(mock_emit: AsyncMock) -> None:
    record_intent("c1", {"type": "cancel_pipeline", "signal_id": "sig-9"})
    out = _run(apply_operator_intents(None, "c1", "ingest", None))
    assert out["action"] == "cancel"
    assert "cancel_pipeline" in out["reason"]
    assert out["target_stage"] is None
    mock_emit.assert_awaited_once()
    kwargs = mock_emit.await_args.kwargs
    assert kwargs["correlation_id"] == "c1"
    assert kwargs["applied_intent_type"] == "cancel_pipeline"
    assert kwargs["resolved_action"] == "cancel"
    assert kwargs["signal_id"] == "sig-9"


@patch("python.helpers.apply_operator_intents.emit_operator_intent_applied", new_callable=AsyncMock)
def test_precedence_cancel_over_retry(mock_emit: AsyncMock) -> None:
    record_intent("c2", {"type": "retry_stage", "target_stage": "t1"})
    record_intent("c2", {"type": "cancel_pipeline"})
    out = _run(apply_operator_intents(None, "c2", "x", {}))
    assert out["action"] == "cancel"
    mock_emit.assert_awaited_once()


@patch("python.helpers.apply_operator_intents.emit_operator_intent_applied", new_callable=AsyncMock)
def test_legacy_retry_maps_to_retry(mock_emit: AsyncMock) -> None:
    record_intent("c3", {"type": "retry", "stage": "reparse"})
    out = _run(apply_operator_intents(None, "c3", "cur", {}))
    assert out["action"] == "retry"
    assert out["target_stage"] == "reparse"


@patch("python.helpers.apply_operator_intents.emit_operator_intent_applied", new_callable=AsyncMock)
def test_step_decision_approve_and_reject(mock_emit: AsyncMock) -> None:
    record_intent("c4", {"type": "step_decision", "decision": "approve", "step_id": "s1"})
    out = _run(apply_operator_intents(None, "c4", "gate", {}))
    assert out["action"] == "continue"
    mock_emit.reset_mock()

    record_intent("c5", {"type": "step_decision", "decision": "reject"})
    out2 = _run(apply_operator_intents(None, "c5", "gate", {}))
    assert out2["action"] == "cancel"
    assert mock_emit.await_count == 1


@patch("python.helpers.apply_operator_intents.emit_operator_intent_applied", new_callable=AsyncMock)
def test_skip_force_and_unrecognized(mock_emit: AsyncMock) -> None:
    record_intent("c6", {"type": "skip_stage", "target_stage": "next"})
    out = _run(apply_operator_intents(None, "c6", "a", {}))
    assert out["action"] == "skip"
    assert out["target_stage"] == "next"
    mock_emit.reset_mock()

    record_intent("c7", {"type": "force_stage"})
    out2 = _run(apply_operator_intents(None, "c7", "b", {}))
    assert out2["action"] == "force"
    mock_emit.reset_mock()

    record_intent("c8", {"type": "unknown_xyz"})
    out3 = _run(apply_operator_intents(None, "c8", "b", {}))
    assert out3["action"] == "continue"
    assert out3["reason"] == "no_recognized_operator_intents"
    mock_emit.assert_not_called()


@patch("python.helpers.apply_operator_intents.emit_operator_intent_applied", new_callable=AsyncMock)
def test_intents_consumed_even_when_unrecognized(mock_emit: AsyncMock) -> None:
    record_intent("c9", {"type": "unknown"})
    _run(apply_operator_intents(None, "c9", "s", {}))
    assert take_intents("c9") == []
    mock_emit.assert_not_called()


@patch("python.helpers.apply_operator_intents.emit_operator_intent_applied", new_callable=AsyncMock)
def test_pause_pipeline(mock_emit: AsyncMock) -> None:
    record_intent("p1", {"type": "pause_pipeline"})
    out = _run(apply_operator_intents(None, "p1", "s", {}))
    assert out["action"] == "pause"
    mock_emit.assert_awaited_once()


@patch("python.helpers.apply_operator_intents.emit_operator_intent_applied", new_callable=AsyncMock)
def test_tool_name_passed_through(mock_emit: AsyncMock) -> None:
    record_intent("f1", {"type": "force_stage", "tool_name": "  code_exec  "})
    out = _run(apply_operator_intents(None, "f1", "s", {}))
    assert out["action"] == "force"
    assert out["tool_name"] == "code_exec"
