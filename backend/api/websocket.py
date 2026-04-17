"""
WebSocket endpoints for live video streaming and real-time events.
"""

import asyncio
import json
import logging
from datetime import datetime

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from agents.event_bus import EventBus, Event, EventType

logger = logging.getLogger(__name__)

router = APIRouter(tags=["WebSocket"])

# Track connected clients
connected_clients: dict[str, list[WebSocket]] = {
    "events": [],
    "video": [],
}


@router.websocket("/ws/events")
async def websocket_events(websocket: WebSocket):
    """
    WebSocket endpoint for real-time incident events.
    Broadcasts all events from the event bus to connected dashboard clients.
    """
    await websocket.accept()
    connected_clients["events"].append(websocket)
    logger.info(f"Events WebSocket connected ({len(connected_clients['events'])} clients)")

    event_bus = EventBus.get_instance()

    # Register a handler that forwards events to this WebSocket
    async def forward_event(event: Event):
        try:
            # Only forward relevant event types
            if event.type in (
                EventType.INCIDENT_DETECTED,
                EventType.INCIDENT_CLASSIFIED,
                EventType.SEVERITY_ASSESSED,
                EventType.ALERT_DISPATCHED,
                EventType.REROUTE_SUGGESTED,
                EventType.TRACKING_UPDATE,
                EventType.PROCESSING_STATUS,
            ):
                message = {
                    "type": event.type.value,
                    "data": _serialize_event_data(event.data),
                    "source": event.source,
                    "timestamp": event.timestamp.isoformat(),
                    "event_id": event.event_id,
                }
                await websocket.send_json(message)
        except Exception:
            pass  # Client may have disconnected

    event_bus.subscribe_all(forward_event)

    try:
        while True:
            # Keep connection alive, receive any client messages
            data = await websocket.receive_text()
            # Handle client commands (e.g., filter events)
            try:
                command = json.loads(data)
                if command.get("type") == "ping":
                    await websocket.send_json({"type": "pong", "timestamp": datetime.utcnow().isoformat()})
            except json.JSONDecodeError:
                pass

    except WebSocketDisconnect:
        connected_clients["events"].remove(websocket)
        logger.info(f"Events WebSocket disconnected ({len(connected_clients['events'])} clients)")


@router.websocket("/ws/video/{source_id}")
async def websocket_video(websocket: WebSocket, source_id: str):
    """
    WebSocket endpoint for live annotated video frames.
    Sends JPEG-encoded frames as binary data.
    """
    await websocket.accept()
    connected_clients["video"].append(websocket)
    logger.info(f"Video WebSocket connected for source {source_id}")

    event_bus = EventBus.get_instance()
    frame_queue: asyncio.Queue = asyncio.Queue(maxsize=5)

    # Subscribe to frame events for this source
    async def capture_frame(event: Event):
        if event.type == EventType.FRAME_READY and event.data.get("source_id") == source_id:
            try:
                frame_queue.put_nowait(event.data)
            except asyncio.QueueFull:
                pass  # Drop frames if client can't keep up

    event_bus.subscribe(EventType.FRAME_READY, capture_frame)

    try:
        while True:
            try:
                frame_data = await asyncio.wait_for(frame_queue.get(), timeout=5.0)
                frame = frame_data.get("frame")

                if frame is not None:
                    from core.video_processor import VideoProcessor
                    jpeg_bytes = VideoProcessor.frame_to_jpeg(frame, quality=70)
                    await websocket.send_bytes(jpeg_bytes)

            except asyncio.TimeoutError:
                # Send keepalive
                await websocket.send_json({"type": "keepalive"})

    except WebSocketDisconnect:
        connected_clients["video"].remove(websocket)
        event_bus.unsubscribe(EventType.FRAME_READY, capture_frame)
        logger.info(f"Video WebSocket disconnected for source {source_id}")


def _serialize_event_data(data: dict) -> dict:
    """Serialize event data for JSON transmission (remove non-serializable objects)."""
    serialized = {}
    for key, value in data.items():
        if key == "frame":
            continue  # Don't send frame data over events WebSocket
        if isinstance(value, datetime):
            serialized[key] = value.isoformat()
        elif isinstance(value, (str, int, float, bool, list, dict, type(None))):
            serialized[key] = value
        else:
            serialized[key] = str(value)
    return serialized
