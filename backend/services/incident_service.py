"""
Incident service — Business logic for incident lifecycle management.
Handles creating incidents from detection events and persisting to database.
"""

import logging
import uuid
from datetime import datetime

from sqlalchemy import select

from models.orm import Incident, Alert
from agents.event_bus import EventBus, Event, EventType

logger = logging.getLogger(__name__)


class IncidentService:
    """Manages incident lifecycle from detection to resolution."""

    def __init__(self, session_factory):
        self.session_factory = session_factory
        self.event_bus = EventBus.get_instance()
        self._setup_listeners()

    def _setup_listeners(self):
        """Subscribe to relevant events for database persistence."""
        self.event_bus.subscribe(EventType.SEVERITY_ASSESSED, self._on_severity_assessed)
        self.event_bus.subscribe(EventType.ALERT_DISPATCHED, self._on_alert_dispatched)

    async def _on_severity_assessed(self, event: Event):
        """Create an incident record when severity is assessed."""
        data = event.data
        try:
            session = self.session_factory()
            try:
                incident = Incident(
                    id=str(uuid.uuid4()),
                    incident_type=data.get("classified_type", "unknown"),
                    severity=data.get("severity", "low"),
                    confidence=data.get("confidence", 0.0),
                    timestamp=datetime.utcnow(),
                    frame_number=data.get("frame_number", 0),
                    bounding_boxes={
                        "boxes": data.get("bounding_boxes", []),
                        "tracks": data.get("involved_tracks", []),
                    },
                    vehicle_count=data.get("vehicle_count", 0),
                    description=data.get("description", ""),
                    location=data.get("location"),
                )
                session.add(incident)
                session.commit()
                logger.info(f"Incident saved: {incident.id} ({incident.incident_type}/{incident.severity})")
            except Exception as e:
                session.rollback()
                raise
            finally:
                session.close()
        except Exception as e:
            logger.error(f"Failed to save incident: {e}")

    async def _on_alert_dispatched(self, event: Event):
        """Create an alert record when alert is dispatched."""
        data = event.data
        try:
            session = self.session_factory()
            try:
                result = session.execute(
                    select(Incident).order_by(Incident.created_at.desc()).limit(1)
                )
                incident = result.scalar_one_or_none()

                alert = Alert(
                    id=str(uuid.uuid4()),
                    incident_id=incident.id if incident else "",
                    alert_type="dashboard",
                    message=data.get("message", ""),
                    dispatched_at=datetime.utcnow(),
                )
                session.add(alert)
                session.commit()
            except Exception as e:
                session.rollback()
                raise
            finally:
                session.close()
        except Exception as e:
            logger.error(f"Failed to save alert: {e}")
