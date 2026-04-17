"""
Abstract base agent class for the multi-agent system.

All agents inherit from this to get event bus integration,
logging, and lifecycle management.
"""

import logging
from abc import ABC, abstractmethod

from agents.event_bus import EventBus, Event, EventType

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """
    Abstract base class for all agents in the traffic incident system.

    Subclasses must implement:
    - process(event): Handle an incoming event
    - subscribed_events: List of event types this agent handles
    """

    def __init__(self, name: str):
        self.name = name
        self.event_bus = EventBus.get_instance()
        self.is_active = False
        self.events_processed = 0
        self._logger = logging.getLogger(f"agent.{name}")

    @property
    @abstractmethod
    def subscribed_events(self) -> list[EventType]:
        """Event types this agent subscribes to."""
        ...

    @abstractmethod
    async def process(self, event: Event):
        """Process an incoming event."""
        ...

    def register(self):
        """Register this agent's event handlers with the event bus."""
        for event_type in self.subscribed_events:
            self.event_bus.subscribe(event_type, self._handle_event)
        self.is_active = True
        self._logger.info(f"Agent '{self.name}' registered for events: {[e.value for e in self.subscribed_events]}")

    def unregister(self):
        """Unregister this agent from the event bus."""
        for event_type in self.subscribed_events:
            self.event_bus.unsubscribe(event_type, self._handle_event)
        self.is_active = False
        self._logger.info(f"Agent '{self.name}' unregistered")

    async def _handle_event(self, event: Event):
        """Internal event handler with error handling and metrics."""
        try:
            await self.process(event)
            self.events_processed += 1
        except Exception as e:
            self._logger.error(f"Agent '{self.name}' error processing {event.type.value}: {e}")

    async def emit(self, event_type: EventType, data: dict):
        """Convenience method to publish an event from this agent."""
        event = Event(
            type=event_type,
            data=data,
            source=self.name,
        )
        await self.event_bus.publish(event)

    @property
    def status(self) -> dict:
        """Get agent status."""
        return {
            "name": self.name,
            "active": self.is_active,
            "events_processed": self.events_processed,
            "subscribed_to": [e.value for e in self.subscribed_events],
        }
