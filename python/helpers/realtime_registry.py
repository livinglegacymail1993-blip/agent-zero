from __future__ import annotations

import threading
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from python.helpers.websocket_manager import WebSocketManager

# Same namespace as state sync / live UI subscribers.
REALTIME_BROADCAST_NAMESPACE = "/state_sync"

_holder: dict[str, WebSocketManager | None] = {"manager": None}
_lock = threading.RLock()


def set_websocket_manager(manager: WebSocketManager | None) -> None:
    with _lock:
        _holder["manager"] = manager


def get_websocket_manager() -> WebSocketManager | None:
    with _lock:
        return _holder.get("manager")
