"""
Severity Analysis Agent — Estimates the severity level of classified incidents.
"""

import logging

from agents.base_agent import BaseAgent
from agents.event_bus import Event, EventType

logger = logging.getLogger(__name__)


# Vehicle weight factors for severity estimation
VEHICLE_WEIGHT = {
    "car": 1.0,
    "motorcycle": 0.8,
    "bicycle": 0.5,
    "bus": 2.0,
    "truck": 2.5,
    "person": 0.3,
}


class SeverityAgent(BaseAgent):
    """
    Estimates incident severity based on multiple factors:
    - Number of vehicles involved
    - Types of vehicles (truck > car > motorcycle)
    - Speed at time of incident
    - Duration of incident
    - Confidence of detection
    """

    def __init__(self):
        super().__init__("severity_agent")

    @property
    def subscribed_events(self) -> list[EventType]:
        return [EventType.INCIDENT_CLASSIFIED]

    async def process(self, event: Event):
        """Assess severity of a classified incident."""
        data = event.data
        classified_type = data.get("classified_type", "unknown")
        sub_type = data.get("sub_type", "general")
        vehicle_count = data.get("vehicle_count", 0)
        speed = data.get("speed_at_incident", 0.0)
        confidence = data.get("confidence", 0.0)
        tracks = data.get("involved_tracks", [])

        # Calculate severity score (0-100)
        score = self._calculate_severity_score(
            classified_type=classified_type,
            sub_type=sub_type,
            vehicle_count=vehicle_count,
            speed=speed,
            confidence=confidence,
        )

        # Map score to severity level
        severity = self._score_to_level(score)

        # Build severity assessment
        factors = []
        if vehicle_count >= 3:
            factors.append(f"Multi-vehicle ({vehicle_count} vehicles)")
        if speed > 15:
            factors.append(f"High speed ({speed:.1f} px/frame)")
        if classified_type == "accident":
            factors.append(f"Collision type: {sub_type}")
        if classified_type == "congestion":
            factors.append("Traffic congestion")

        await self.emit(EventType.SEVERITY_ASSESSED, {
            **data,
            "severity": severity,
            "severity_score": round(score, 1),
            "severity_factors": factors,
        })

        logger.info(
            f"Severity assessed: {severity} (score={score:.1f}) "
            f"for {classified_type}/{sub_type}"
        )

    @staticmethod
    def _calculate_severity_score(
        classified_type: str,
        sub_type: str,
        vehicle_count: int,
        speed: float,
        confidence: float,
    ) -> float:
        """Calculate a severity score from 0 to 100."""
        score = 0.0

        # Base score by incident type
        type_scores = {
            "accident": 50,
            "collision": 45,
            "vehicle_breakdown": 20,
            "congestion": 30,
            "pedestrian_incident": 60,
            "wrong_way": 55,
            "fire": 70,
            "unknown": 15,
        }
        score += type_scores.get(classified_type, 15)

        # Sub-type modifier
        subtype_mods = {
            "multi_vehicle": 20,
            "head_on": 15,
            "rear_end": 10,
            "side_impact": 12,
            "swerve": 8,
            "sudden_stop": 10,
            "stalled": 0,
            "traffic_jam": 5,
        }
        score += subtype_mods.get(sub_type, 0)

        # Vehicle count factor
        score += min(vehicle_count * 5, 20)

        # Speed factor (higher speed = more severe)
        if speed > 20:
            score += 15
        elif speed > 10:
            score += 10
        elif speed > 5:
            score += 5

        # Confidence weight (low confidence = reduce score)
        score *= max(0.5, confidence)

        return min(score, 100)

    @staticmethod
    def _score_to_level(score: float) -> str:
        """Convert numeric score to severity level."""
        if score >= 70:
            return "critical"
        elif score >= 50:
            return "high"
        elif score >= 30:
            return "medium"
        else:
            return "low"
