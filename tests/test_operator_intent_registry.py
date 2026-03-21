import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from python.helpers.operator_intent_registry import (  # noqa: E402
    peek_intents,
    record_intent,
    take_intents,
)


def test_operator_intent_roundtrip() -> None:
    cid = "corr-1"
    record_intent(cid, {"type": "retry", "job_id": "j1"})
    assert len(peek_intents(cid)) == 1
    taken = take_intents(cid)
    assert len(taken) == 1
    assert taken[0]["type"] == "retry"
    assert take_intents(cid) == []
