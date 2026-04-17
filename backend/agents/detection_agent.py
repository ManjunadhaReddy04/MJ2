"""
Detection Agent — Processes video frames through the detection pipeline.

Pipeline: Frame → YOLOv8 Detection → ByteTrack Tracking → Accident Detection
Publishes detection results and incident events to the event bus.
"""

import logging
import time

from agents.base_agent import BaseAgent
from agents.event_bus import Event, EventType
from core.detector import VehicleDetector
from core.tracker import MultiObjectTracker
from core.accident_detector import AccidentDetector
from config import settings

logger = logging.getLogger(__name__)


class DetectionAgent(BaseAgent):
    """
    The primary agent that runs the AI detection pipeline on video frames.

    Subscribes to FRAME_READY events and publishes:
    - DETECTION_COMPLETE: Raw detections for each frame
    - TRACKING_UPDATE: Tracked objects with IDs and trajectories
    - INCIDENT_DETECTED: When accidents/incidents are detected
    """

    def __init__(self):
        super().__init__("detection_agent")

        # Initialize detection components
        self.detector = VehicleDetector(
            model_path=settings.YOLO_MODEL,
            confidence=settings.CONFIDENCE_THRESHOLD,
            iou_threshold=settings.IOU_THRESHOLD,
            classes=settings.DETECTION_CLASSES,
        )
        self.tracker = MultiObjectTracker(
            iou_threshold=0.3,
            max_missed=15,
            min_hits=3,
        )
        self.accident_detector = AccidentDetector(
            collision_iou_threshold=settings.COLLISION_IOU_THRESHOLD,
            sudden_stop_speed_threshold=settings.SUDDEN_STOP_SPEED_THRESHOLD,
            speed_drop_ratio=settings.SPEED_DROP_RATIO,
            abnormal_angle_threshold=settings.ABNORMAL_ANGLE_THRESHOLD,
            stationary_frames_threshold=settings.STATIONARY_FRAMES_THRESHOLD,
        )

        self.total_detections = 0
        self.total_incidents = 0

    @property
    def subscribed_events(self) -> list[EventType]:
        return [EventType.FRAME_READY]

    async def process(self, event: Event):
        """Process a single frame through the detection pipeline."""
        frame = event.data.get("frame")
        frame_number = event.data.get("frame_number", 0)
        source_id = event.data.get("source_id", "")

        if frame is None:
            return

        start_time = time.time()

        # Step 1: Run YOLOv8 detection
        detections = self.detector.detect(frame)
        self.total_detections += len(detections)

        # Step 2: Update tracker
        active_tracks = self.tracker.update(detections)
        track_dicts = [t.to_dict() for t in active_tracks]

        # Step 3: Publish detection results
        await self.emit(EventType.DETECTION_COMPLETE, {
            "frame_number": frame_number,
            "source_id": source_id,
            "detections": detections,
            "detection_count": len(detections),
        })

        # Step 4: Publish tracking update
        await self.emit(EventType.TRACKING_UPDATE, {
            "frame_number": frame_number,
            "source_id": source_id,
            "tracks": track_dicts,
            "active_tracks": len(active_tracks),
        })

        # Step 5: Run accident detection
        incidents = self.accident_detector.analyze(active_tracks, frame_number)

        if incidents:
            self.total_incidents += len(incidents)
            for incident in incidents:
                await self.emit(EventType.INCIDENT_DETECTED, {
                    "frame_number": frame_number,
                    "source_id": source_id,
                    "incident_type": incident.incident_type,
                    "confidence": incident.confidence,
                    "involved_tracks": incident.involved_tracks,
                    "bounding_boxes": incident.bounding_boxes,
                    "vehicle_count": incident.vehicle_count,
                    "description": incident.description,
                    "speed_at_incident": incident.speed_at_incident,
                    "severity_hint": incident.severity_hint,
                    "timestamp": incident.timestamp,
                })

        elapsed = time.time() - start_time
        if frame_number % 50 == 0:
            logger.info(
                f"Frame {frame_number}: {len(detections)} detections, "
                f"{len(active_tracks)} tracks, {len(incidents)} incidents "
                f"({elapsed * 1000:.0f}ms)"
            )

    def reset(self):
        """Reset tracker and detector state for a new video."""
        self.tracker.reset()
        self.accident_detector._recent_incidents.clear()
