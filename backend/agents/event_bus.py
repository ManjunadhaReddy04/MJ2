"""
Event bus for multi-agent communication.

Provides an async pub/sub message system that allows agents to communicate
via typed events without direct coupling.
"""

import asyncio
import logging
from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Coroutine
from collections import defaultdict

logger = logging.getLogger(__name__)


class EventType(str, Enum):
    """Types of events flowing through the system."""
    FRAME_READY = "frame_ready"
    DETECTION_COMPLETE = "detection_complete"
    TRACKING_UPDATE = "tracking_update"
    INCIDENT_DETECTED = "incident_detected"
    INCIDENT_CLASSIFIED = "incident_classified"
    SEVERITY_ASSESSED = "severity_assessed"
    ALERT_DISPATCHED = "alert_dispatched"
    REROUTE_SUGGESTED = "reroute_suggested"
    VIDEO_STARTED = "video_started"
    VIDEO_STOPPED = "video_stopped"
    PROCESSING_STATUS = "processing_status"


@dataclass
class Event:
    """An event flowing through the event bus."""
    type: EventType
    data: dict = field(default_factory=dict)
    source: str = ""
    timestamp: datetime = field(default_factory=datetime.utcnow)
    event_id: str = ""

    def __post_init__(self):
        if not self.event_id:
            import uuid
            self.event_id = str(uuid.uuid4())[:8]


# Type alias for event handlers
EventHandler = Callable[[Event], Coroutine[Any, Any, None]]


class EventBus:
    """
    Async event bus for agent-to-agent communication.

    Supports:
    - Publishing events to all subscribers
    - Subscribing handlers to specific event types
    - Event history for debugging
    - Non-blocking event dispatch
    """

    _instance = None

    def __init__(self):
        self._subscribers: dict[EventType, list[EventHandler]] = defaultdict(list)
        self._event_queue: asyncio.Queue = asyncio.Queue(maxsize=1000)
        self._history: list[Event] = []
        self._max_history = 500
        self._running = False
        self._process_task: asyncio.Task | None = None
        # Subscribers for ALL events (for WebSocket broadcasting)
        self._global_subscribers: list[EventHandler] = []

    @classmethod
    def get_instance(cls) -> "EventBus":
        """Get or create the singleton event bus instance."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @classmethod
    def reset(cls):
        """Reset the singleton (for testing)."""
        if cls._instance is not None:
            cls._instance.stop()
            cls._instance = None

    def subscribe(self, event_type: EventType, handler: EventHandler):
        """Subscribe a handler to a specific event type."""
        self._subscribers[event_type].append(handler)
        logger.debug(f"Handler subscribed to {event_type.value}")

    def subscribe_all(self, handler: EventHandler):
        """Subscribe a handler to ALL events."""
        self._global_subscribers.append(handler)

    def unsubscribe(self, event_type: EventType, handler: EventHandler):
        """Unsubscribe a handler from an event type."""
        if handler in self._subscribers[event_type]:
            self._subscribers[event_type].remove(handler)

    async def publish(self, event: Event):
        """Publish an event to the bus."""
        try:
            self._event_queue.put_nowait(event)
        except asyncio.QueueFull:
            logger.warning(f"Event queue full, dropping event: {event.type.value}")

    async def _process_events(self):
        """Background task that processes events from the queue."""
        self._running = True
        logger.info("Event bus started processing")

        while self._running:
            try:
                event = await asyncio.wait_for(
                    self._event_queue.get(),
                    timeout=1.0,
                )

                # Store in history
                self._history.append(event)
                if len(self._history) > self._max_history:
                    self._history = self._history[-self._max_history:]

                # Dispatch to type-specific subscribers
                handlers = self._subscribers.get(event.type, [])
                for handler in handlers:
                    try:
                        await handler(event)
                    except Exception as e:
                        logger.error(f"Error in event handler for {event.type.value}: {e}")

                # Dispatch to global subscribers
                for handler in self._global_subscribers:
                    try:
                        await handler(event)
                    except Exception as e:
                        logger.error(f"Error in global event handler: {e}")

            except asyncio.TimeoutError:
                continue
            except Exception as e:
                logger.error(f"Event bus error: {e}")

        logger.info("Event bus stopped")

    def start(self):
        """Start the event processing loop."""
        if self._process_task is None or self._process_task.done():
            self._process_task = asyncio.create_task(self._process_events())

    def stop(self):
        """Stop the event processing loop."""
        self._running = False
        if self._process_task and not self._process_task.done():
            self._process_task.cancel()

    def get_recent_events(self, count: int = 50, event_type: EventType = None) -> list[Event]:
        """Get recent events from history."""
        events = self._history
        if event_type:
            events = [e for e in events if e.type == event_type]
        return events[-count:]

    @property
    def stats(self) -> dict:
        """Get event bus statistics."""
        return {
            "total_events": len(self._history),
            "queue_size": self._event_queue.qsize(),
            "subscribers": {
                k.value: len(v) for k, v in self._subscribers.items() if v
            },
            "global_subscribers": len(self._global_subscribers),
            "running": self._running,
        }
