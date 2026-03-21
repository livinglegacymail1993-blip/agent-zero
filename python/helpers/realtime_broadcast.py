from __future__ import annotations

from typing import TYPE_CHECKING, Any, Iterable

from python.helpers.realtime_event_envelope import (
    REALTIME_SOCKET_EVENT_NAME,
    build_realtime_event_envelope,
)

if TYPE_CHECKING:
    from python.helpers.websocket_manager import WebSocketManager


async def broadcast_realtime_v1(
    manager: WebSocketManager,
    *,
    namespace: str,
    event_type: str,
    source: str,
    entity_type: str,
    entity_id: str,
    payload: dict[str, Any] | None = None,
    pipeline_id: str | None = None,
    exclude_sids: str | Iterable[str] | None = None,
    handler_id: str | None = None,
) -> None:
    """Broadcast a normalized realtime v1 envelope on the shared ``realtime_event`` channel."""
    envelope = build_realtime_event_envelope(
        event_type=event_type,
        source=source,
        entity_type=entity_type,
        entity_id=entity_id,
        payload=payload,
        pipeline_id=pipeline_id,
    )
    await manager.broadcast(
        namespace,
        REALTIME_SOCKET_EVENT_NAME,
        envelope,
        exclude_sids=exclude_sids,
        handler_id=handler_id,
        envelope_format="realtime_v1",
    )
