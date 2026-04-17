"""
Classification Agent — Determines the specific type of traffic incident.

Takes raw incident detections and classifies them into precise categories.
"""

import logging

from agents.base_agent import BaseAgent
from agents.event_bus import Event, EventType

logger = logging.getLogger(__name__)


class ClassificationAgent(BaseAgent):
    """
    Classifies detected incidents into specific categories.

    Categories:
    - accident (head-on, rear-end, side-impact, multi-vehicle)
    - vehicle_breakdown
    - congestion
    - pedestrian_incident
    - wrong_way
    - fire
    """

    def __init__(self):
        super().__init__("classification_agent")

    @property
    def subscribed_events(self) -> list[EventType]:
        return [EventType.INCIDENT_DETECTED]

    async def process(self, event: Event):
        """Classify the incident type based on available data."""
        data = event.data
        incident_type = data.get("incident_type", "unknown")
        vehicle_count = data.get("vehicle_count", 0)
        bounding_boxes = data.get("bounding_boxes", [])
        speed = data.get("speed_at_incident", 0.0)
        description = data.get("description", "")

        # Classify collision subtypes
        classified_type = incident_type
        sub_type = "general"

        if incident_type == "collision":
            if vehicle_count >= 3:
                sub_type = "multi_vehicle"
                classified_type = "accident"
            elif vehicle_count == 2 and len(bounding_boxes) == 2:
                # Analyze relative positions of bounding boxes
                sub_type = self._classify_collision_type(bounding_boxes)
                classified_type = "accident"
            else:
                classified_type = "accident"

        elif incident_type == "accident":
            if "sudden stop" in description.lower():
                sub_type = "sudden_stop"
            elif "trajectory" in description.lower():
                sub_type = "swerve"

        elif incident_type == "vehicle_breakdown":
            sub_type = "stalled"

        elif incident_type == "congestion":
            sub_type = "traffic_jam"

        # Publish classification result
        await self.emit(EventType.INCIDENT_CLASSIFIED, {
            **data,
            "classified_type": classified_type,
            "sub_type": sub_type,
            "classification_confidence": self._get_classification_confidence(
                incident_type, sub_type, vehicle_count, speed
            ),
        })

        logger.info(
            f"Classified incident: {classified_type}/{sub_type} "
            f"(original: {incident_type})"
        )

    @staticmethod
    def _classify_collision_type(bboxes: list[list[float]]) -> str:
        """
        Classify collision subtype based on relative bounding box positions.

        Returns: 'head_on', 'rear_end', 'side_impact', or 'general'
        """
        if len(bboxes) < 2:
            return "general"

        b1, b2 = bboxes[0], bboxes[1]

        # Centers
        cx1 = (b1[0] + b1[2]) / 2
        cy1 = (b1[1] + b1[3]) / 2
        cx2 = (b2[0] + b2[2]) / 2
        cy2 = (b2[1] + b2[3]) / 2

        dx = abs(cx1 - cx2)
        dy = abs(cy1 - cy2)

        # Relative widths/heights
        w1 = b1[2] - b1[0]
        h1 = b1[3] - b1[1]

        if dy > dx * 1.5:
            # Vertically aligned → likely rear-end
            return "rear_end"
        elif dx > dy * 1.5:
            # Horizontally aligned → likely side-impact
            return "side_impact"
        else:
            return "head_on"

    @staticmethod
    def _get_classification_confidence(
        incident_type: str,
        sub_type: str,
        vehicle_count: int,
        speed: float,
    ) -> float:
        """Estimate classification confidence based on available signals."""
        base_confidence = 0.6

        # More vehicles = more confident it's a real incident
        if vehicle_count >= 2:
            base_confidence += 0.1
        if vehicle_count >= 3:
            base_confidence += 0.1

        # Higher speed = more confidence in collision
        if speed > 10 and incident_type in ("collision", "accident"):
            base_confidence += 0.1

        return min(base_confidence, 0.95)
