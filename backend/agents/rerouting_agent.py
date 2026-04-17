"""
Traffic Rerouting Agent — Suggests traffic management actions for incidents.
"""

import logging

from agents.base_agent import BaseAgent
from agents.event_bus import Event, EventType

logger = logging.getLogger(__name__)


class ReroutingAgent(BaseAgent):
    """
    Suggests traffic management actions based on incident severity and type.

    Output includes:
    - Estimated affected lanes
    - Duration predictions
    - Rerouting recommendations
    """

    def __init__(self):
        super().__init__("rerouting_agent")

    @property
    def subscribed_events(self) -> list[EventType]:
        return [EventType.SEVERITY_ASSESSED]

    async def process(self, event: Event):
        """Generate rerouting suggestions for assessed incidents."""
        data = event.data
        severity = data.get("severity", "low")
        classified_type = data.get("classified_type", "unknown")
        vehicle_count = data.get("vehicle_count", 0)
        severity_score = data.get("severity_score", 0)

        # Only generate rerouting for significant incidents
        if severity in ("low",):
            return

        # Estimate impact
        affected_lanes = self._estimate_affected_lanes(
            classified_type, vehicle_count, severity_score
        )
        estimated_duration = self._estimate_duration(
            classified_type, severity, vehicle_count
        )
        recommendations = self._generate_recommendations(
            classified_type, severity, affected_lanes
        )

        reroute_data = {
            **data,
            "affected_lanes": affected_lanes,
            "estimated_duration_minutes": estimated_duration,
            "recommendations": recommendations,
            "requires_emergency": severity in ("high", "critical"),
        }

        await self.emit(EventType.REROUTE_SUGGESTED, reroute_data)

        logger.info(
            f"Rerouting suggestion: {affected_lanes} lanes affected, "
            f"~{estimated_duration}min duration, "
            f"{len(recommendations)} recommendations"
        )

    @staticmethod
    def _estimate_affected_lanes(
        incident_type: str,
        vehicle_count: int,
        severity_score: float,
    ) -> int:
        """Estimate the number of affected lanes."""
        if incident_type == "congestion":
            return min(vehicle_count // 3, 4)
        elif incident_type in ("accident", "collision"):
            if severity_score >= 70:
                return 3
            elif severity_score >= 50:
                return 2
            else:
                return 1
        elif incident_type == "vehicle_breakdown":
            return 1
        return 1

    @staticmethod
    def _estimate_duration(
        incident_type: str,
        severity: str,
        vehicle_count: int,
    ) -> int:
        """Estimate incident clearance duration in minutes."""
        base_durations = {
            "accident": {"low": 15, "medium": 30, "high": 60, "critical": 120},
            "collision": {"low": 10, "medium": 25, "high": 45, "critical": 90},
            "vehicle_breakdown": {"low": 10, "medium": 20, "high": 30, "critical": 45},
            "congestion": {"low": 15, "medium": 30, "high": 60, "critical": 90},
            "pedestrian_incident": {"low": 10, "medium": 20, "high": 40, "critical": 60},
            "fire": {"low": 20, "medium": 40, "high": 80, "critical": 120},
        }

        durations = base_durations.get(incident_type, {"low": 10, "medium": 20, "high": 40, "critical": 60})
        duration = durations.get(severity, 20)

        # Additional time for more vehicles
        duration += vehicle_count * 5

        return duration

    @staticmethod
    def _generate_recommendations(
        incident_type: str,
        severity: str,
        affected_lanes: int,
    ) -> list[str]:
        """Generate actionable recommendations for traffic management."""
        recommendations = []

        if severity in ("high", "critical"):
            recommendations.append("Deploy emergency services immediately")
            recommendations.append("Alert traffic control center")

        if affected_lanes >= 2:
            recommendations.append(f"Close {affected_lanes} affected lanes")
            recommendations.append("Activate variable message signs for detour guidance")

        if incident_type == "accident":
            recommendations.append("Dispatch tow trucks for vehicle removal")
            if severity in ("high", "critical"):
                recommendations.append("Request ambulance and fire services")

        elif incident_type == "congestion":
            recommendations.append("Adjust signal timing on alternate routes")
            recommendations.append("Notify navigation apps for rerouting")

        elif incident_type == "vehicle_breakdown":
            recommendations.append("Dispatch roadside assistance")

        elif incident_type == "fire":
            recommendations.append("Dispatch fire department immediately")
            recommendations.append("Evacuate nearby area if necessary")

        if severity != "low":
            recommendations.append("Monitor incident via live camera feed")
            recommendations.append("Update incident status every 10 minutes")

        return recommendations
