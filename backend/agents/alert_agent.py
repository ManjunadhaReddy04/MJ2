"""
Alert Dispatch Agent — Sends alerts for incidents that pass severity thresholds.

Handles alert rate limiting, deduplication, and multi-channel dispatch.
"""

import logging
import time
from datetime import datetime

from agents.base_agent import BaseAgent
from agents.event_bus import Event, EventType
from config import settings

logger = logging.getLogger(__name__)


class AlertAgent(BaseAgent):
    """
    Dispatches alerts for detected incidents.

    Features:
    - Rate limiting to prevent alert storms
    - Severity-based filtering (only alerts for medium+ severity)
    - Multi-channel support (dashboard, webhook, future: email/SMS)
    """

    def __init__(self):
        super().__init__("alert_agent")
        self.alert_history: list[dict] = []
        self._last_alert_time: dict[str, float] = {}
        self.cooldown_seconds = settings.ALERT_COOLDOWN_SECONDS
        self.min_severity_for_alert = "medium"  # Only alert for medium, high, critical

    @property
    def subscribed_events(self) -> list[EventType]:
        return [EventType.SEVERITY_ASSESSED]

    async def process(self, event: Event):
        """Process a severity-assessed incident and decide whether to alert."""
        data = event.data
        severity = data.get("severity", "low")
        classified_type = data.get("classified_type", "unknown")
        source_id = data.get("source_id", "")
        description = data.get("description", "")
        confidence = data.get("confidence", 0.0)
        severity_score = data.get("severity_score", 0)
        severity_factors = data.get("severity_factors", [])

        # Check if severity warrants an alert
        severity_order = {"low": 0, "medium": 1, "high": 2, "critical": 3}
        min_order = severity_order.get(self.min_severity_for_alert, 1)
        current_order = severity_order.get(severity, 0)

        if current_order < min_order:
            logger.debug(f"Skipping alert for {severity} severity incident")
            return

        # Rate limiting
        rate_key = f"{source_id}_{classified_type}"
        now = time.time()

        if rate_key in self._last_alert_time:
            elapsed = now - self._last_alert_time[rate_key]
            if elapsed < self.cooldown_seconds:
                logger.debug(f"Alert rate-limited ({elapsed:.0f}s < {self.cooldown_seconds}s)")
                return

        self._last_alert_time[rate_key] = now

        # Build alert message
        alert = {
            "alert_id": f"alert_{int(now * 1000)}",
            "incident_type": classified_type,
            "severity": severity,
            "severity_score": severity_score,
            "confidence": confidence,
            "description": description,
            "factors": severity_factors,
            "source_id": source_id,
            "timestamp": datetime.utcnow().isoformat(),
            "message": self._build_alert_message(
                classified_type, severity, description, confidence
            ),
        }

        self.alert_history.append(alert)

        # Keep history bounded
        if len(self.alert_history) > 200:
            self.alert_history = self.alert_history[-200:]

        # Dispatch to event bus (for WebSocket broadcasting to dashboard)
        await self.emit(EventType.ALERT_DISPATCHED, alert)

        logger.warning(
            f"🚨 ALERT: [{severity.upper()}] {classified_type} — {description} "
            f"(confidence: {confidence:.0%})"
        )

    @staticmethod
    def _build_alert_message(
        incident_type: str,
        severity: str,
        description: str,
        confidence: float,
    ) -> str:
        """Build a human-readable alert message."""
        severity_emoji = {
            "low": "ℹ️",
            "medium": "⚠️",
            "high": "🔴",
            "critical": "🚨",
        }
        emoji = severity_emoji.get(severity, "⚠️")

        return (
            f"{emoji} {severity.upper()} — {incident_type.replace('_', ' ').title()}\n"
            f"{description}\n"
            f"Confidence: {confidence:.0%}"
        )
