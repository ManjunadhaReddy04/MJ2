"""
Accident and incident detection module.

Analyzes tracked vehicle data to detect collisions, sudden stops,
abnormal trajectories, and other traffic incidents.
"""

import logging
import time
from dataclasses import dataclass, field
from typing import Optional

import numpy as np

from core.tracker import Track, compute_iou

logger = logging.getLogger(__name__)


@dataclass
class IncidentEvent:
    """Represents a detected traffic incident."""
    incident_type: str  # accident, collision, vehicle_breakdown, congestion, etc.
    confidence: float
    frame_number: int
    timestamp: float
    involved_tracks: list[int]
    bounding_boxes: list[list[float]]
    vehicle_count: int
    description: str
    speed_at_incident: float = 0.0
    severity_hint: str = "low"  # Preliminary severity estimate


class AccidentDetector:
    """
    Detects accidents and traffic incidents by analyzing tracked vehicle behavior.

    Detection methods:
    1. Collision detection (IoU overlap between vehicles)
    2. Sudden stop detection (rapid speed drop)
    3. Abnormal trajectory detection (sudden direction change)
    4. Vehicle overlap growth (increasing intersection)
    5. Speed anomaly (vehicle much slower/faster than traffic flow)
    6. Stationary vehicle in active lane
    """

    def __init__(
        self,
        collision_iou_threshold: float = 0.15,
        sudden_stop_speed_threshold: float = 5.0,
        speed_drop_ratio: float = 0.3,
        abnormal_angle_threshold: float = 60.0,
        stationary_frames_threshold: int = 30,
        cooldown_frames: int = 30,
    ):
        self.collision_iou_threshold = collision_iou_threshold
        self.sudden_stop_speed_threshold = sudden_stop_speed_threshold
        self.speed_drop_ratio = speed_drop_ratio
        self.abnormal_angle_threshold = abnormal_angle_threshold
        self.stationary_frames_threshold = stationary_frames_threshold
        self.cooldown_frames = cooldown_frames

        # Track recent incident events to avoid duplicates
        self._recent_incidents: dict[str, int] = {}  # key -> last_frame

    def analyze(self, tracks: list[Track], frame_number: int) -> list[IncidentEvent]:
        """
        Analyze current tracked objects for incidents.

        Args:
            tracks: List of active Track objects
            frame_number: Current frame number

        Returns:
            List of detected IncidentEvent objects
        """
        incidents = []
        current_time = time.time()

        # Get only vehicle tracks (not pedestrians/bicycles for collision)
        vehicle_tracks = [t for t in tracks if t.class_id in {2, 3, 5, 7}]

        # 1. Collision detection
        collision_incidents = self._detect_collisions(vehicle_tracks, frame_number, current_time)
        incidents.extend(collision_incidents)

        # 2. Sudden stop detection
        stop_incidents = self._detect_sudden_stops(vehicle_tracks, frame_number, current_time)
        incidents.extend(stop_incidents)

        # 3. Abnormal trajectory detection
        trajectory_incidents = self._detect_abnormal_trajectory(vehicle_tracks, frame_number, current_time)
        incidents.extend(trajectory_incidents)

        # 4. Stationary vehicle detection
        stationary_incidents = self._detect_stationary_vehicles(vehicle_tracks, frame_number, current_time)
        incidents.extend(stationary_incidents)

        # 5. Congestion detection
        congestion_incidents = self._detect_congestion(vehicle_tracks, frame_number, current_time)
        incidents.extend(congestion_incidents)

        return incidents

    def _is_on_cooldown(self, key: str, frame_number: int) -> bool:
        """Check if an incident key is still in cooldown period."""
        if key in self._recent_incidents:
            last_frame = self._recent_incidents[key]
            if frame_number - last_frame < self.cooldown_frames:
                return True
        return False

    def _record_incident(self, key: str, frame_number: int):
        """Record an incident to prevent duplicate detections."""
        self._recent_incidents[key] = frame_number
        # Clean up old entries
        cutoff = frame_number - self.cooldown_frames * 3
        self._recent_incidents = {
            k: v for k, v in self._recent_incidents.items() if v > cutoff
        }

    def _detect_collisions(
        self, tracks: list[Track], frame_number: int, current_time: float
    ) -> list[IncidentEvent]:
        """Detect collisions via bounding box IoU overlap between vehicles."""
        incidents = []

        for i in range(len(tracks)):
            for j in range(i + 1, len(tracks)):
                t1, t2 = tracks[i], tracks[j]
                iou = compute_iou(t1.bbox, t2.bbox)

                if iou >= self.collision_iou_threshold:
                    key = f"collision_{min(t1.track_id, t2.track_id)}_{max(t1.track_id, t2.track_id)}"
                    if self._is_on_cooldown(key, frame_number):
                        continue

                    # Higher IoU = higher confidence collision
                    confidence = min(iou * 3.0, 0.95)

                    # Severity based on speed
                    max_speed = max(t1.current_speed, t2.current_speed)
                    severity = "low"
                    if max_speed > 15:
                        severity = "high"
                    elif max_speed > 8:
                        severity = "medium"

                    incident = IncidentEvent(
                        incident_type="collision",
                        confidence=round(confidence, 3),
                        frame_number=frame_number,
                        timestamp=current_time,
                        involved_tracks=[t1.track_id, t2.track_id],
                        bounding_boxes=[t1.bbox, t2.bbox],
                        vehicle_count=2,
                        description=f"Potential collision between {t1.class_name}(#{t1.track_id}) and {t2.class_name}(#{t2.track_id}), IoU={iou:.2f}",
                        speed_at_incident=max_speed,
                        severity_hint=severity,
                    )
                    incidents.append(incident)
                    self._record_incident(key, frame_number)
                    logger.info(f"Collision detected: {incident.description}")

        return incidents

    def _detect_sudden_stops(
        self, tracks: list[Track], frame_number: int, current_time: float
    ) -> list[IncidentEvent]:
        """Detect vehicles that stop suddenly (potential accident/breakdown)."""
        incidents = []

        for track in tracks:
            if len(track.speeds) < 10:
                continue

            speeds = list(track.speeds)
            recent_speeds = speeds[-5:]
            older_speeds = speeds[-10:-5]

            avg_recent = np.mean(recent_speeds)
            avg_older = np.mean(older_speeds)

            if avg_older > self.sudden_stop_speed_threshold and avg_recent < avg_older * self.speed_drop_ratio:
                key = f"sudden_stop_{track.track_id}"
                if self._is_on_cooldown(key, frame_number):
                    continue

                confidence = min((avg_older - avg_recent) / avg_older, 0.9)

                incident = IncidentEvent(
                    incident_type="accident",
                    confidence=round(confidence, 3),
                    frame_number=frame_number,
                    timestamp=current_time,
                    involved_tracks=[track.track_id],
                    bounding_boxes=[track.bbox],
                    vehicle_count=1,
                    description=f"Sudden stop: {track.class_name}(#{track.track_id}) speed dropped from {avg_older:.1f} to {avg_recent:.1f}",
                    speed_at_incident=avg_older,
                    severity_hint="medium",
                )
                incidents.append(incident)
                self._record_incident(key, frame_number)
                logger.info(f"Sudden stop detected: {incident.description}")

        return incidents

    def _detect_abnormal_trajectory(
        self, tracks: list[Track], frame_number: int, current_time: float
    ) -> list[IncidentEvent]:
        """Detect vehicles with sudden direction changes (spin-out, swerve)."""
        incidents = []

        for track in tracks:
            if len(track.history) < 5:
                continue

            history = list(track.history)
            # Calculate direction changes over recent history
            directions = []
            for k in range(1, min(len(history), 8)):
                dx = history[-k][0] - history[-k - 1][0] if k + 1 <= len(history) else 0
                dy = history[-k][1] - history[-k - 1][1] if k + 1 <= len(history) else 0
                if abs(dx) > 0.5 or abs(dy) > 0.5:
                    directions.append(np.degrees(np.arctan2(dy, dx)))

            if len(directions) < 3:
                continue

            # Check for sharp direction changes
            for k in range(1, len(directions)):
                angle_diff = abs(directions[k] - directions[k - 1])
                if angle_diff > 180:
                    angle_diff = 360 - angle_diff

                if angle_diff > self.abnormal_angle_threshold:
                    key = f"trajectory_{track.track_id}"
                    if self._is_on_cooldown(key, frame_number):
                        break

                    confidence = min(angle_diff / 180.0, 0.85)

                    incident = IncidentEvent(
                        incident_type="accident",
                        confidence=round(confidence, 3),
                        frame_number=frame_number,
                        timestamp=current_time,
                        involved_tracks=[track.track_id],
                        bounding_boxes=[track.bbox],
                        vehicle_count=1,
                        description=f"Abnormal trajectory: {track.class_name}(#{track.track_id}) changed direction by {angle_diff:.0f}°",
                        speed_at_incident=track.current_speed,
                        severity_hint="medium",
                    )
                    incidents.append(incident)
                    self._record_incident(key, frame_number)
                    logger.info(f"Abnormal trajectory: {incident.description}")
                    break

        return incidents

    def _detect_stationary_vehicles(
        self, tracks: list[Track], frame_number: int, current_time: float
    ) -> list[IncidentEvent]:
        """Detect vehicles that are stationary for too long (potential breakdown)."""
        incidents = []

        for track in tracks:
            if track.age < self.stationary_frames_threshold:
                continue

            if track.is_stationary and track.hits > self.stationary_frames_threshold:
                key = f"stationary_{track.track_id}"
                if self._is_on_cooldown(key, frame_number):
                    continue

                incident = IncidentEvent(
                    incident_type="vehicle_breakdown",
                    confidence=0.6,
                    frame_number=frame_number,
                    timestamp=current_time,
                    involved_tracks=[track.track_id],
                    bounding_boxes=[track.bbox],
                    vehicle_count=1,
                    description=f"Stationary vehicle: {track.class_name}(#{track.track_id}) stopped for {track.age} frames",
                    speed_at_incident=0.0,
                    severity_hint="low",
                )
                incidents.append(incident)
                self._record_incident(key, frame_number)

        return incidents

    def _detect_congestion(
        self, tracks: list[Track], frame_number: int, current_time: float
    ) -> list[IncidentEvent]:
        """Detect traffic congestion (many slow-moving vehicles)."""
        if len(tracks) < 5:
            return []

        key = f"congestion_{frame_number // 100}"
        if self._is_on_cooldown(key, frame_number):
            return []

        slow_count = sum(1 for t in tracks if t.avg_speed < 3.0 and t.age > 10)
        ratio = slow_count / len(tracks) if tracks else 0

        if ratio > 0.6 and slow_count >= 4:
            all_bboxes = [t.bbox for t in tracks[:8]]
            confidence = min(ratio, 0.85)

            incident = IncidentEvent(
                incident_type="congestion",
                confidence=round(confidence, 3),
                frame_number=frame_number,
                timestamp=current_time,
                involved_tracks=[t.track_id for t in tracks],
                bounding_boxes=all_bboxes,
                vehicle_count=len(tracks),
                description=f"Traffic congestion: {slow_count}/{len(tracks)} vehicles moving slowly",
                speed_at_incident=float(np.mean([t.avg_speed for t in tracks])),
                severity_hint="medium" if slow_count < 8 else "high",
            )
            self._record_incident(key, frame_number)
            return [incident]

        return []
