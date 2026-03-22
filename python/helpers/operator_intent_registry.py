"""In-memory operator intents keyed by correlation_id (for execution layer / future hooks)."""

from __future__ import annotations

import threading
from collections import defaultdict
from typing import Any

_lock = threading.RLock()
_by_correlation: dict[str, list[dict[str, Any]]] = defaultdict(list)


def record_intent(correlation_id: str, intent: dict[str, Any]) -> None:
    if not isinstance(correlation_id, str) or not correlation_id.strip():
        return
    cid = correlation_id.strip()
    with _lock:
        entry = dict(intent)
        entry["correlation_id"] = cid
        _by_correlation[cid].append(entry)


def take_intents(correlation_id: str) -> list[dict[str, Any]]:
    """Return and clear queued intents for a pipeline (consumption pattern)."""
    if not isinstance(correlation_id, str) or not correlation_id.strip():
        return []
    cid = correlation_id.strip()
    with _lock:
        pending = _by_correlation.pop(cid, [])
        return pending


def peek_intents(correlation_id: str) -> list[dict[str, Any]]:
    with _lock:
        return list(_by_correlation.get(correlation_id.strip(), []))
