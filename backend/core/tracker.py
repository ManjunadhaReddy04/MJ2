"""
ByteTrack-inspired multi-object tracker for vehicle tracking.

Simplified implementation that tracks objects across frames using
IoU-based association and Kalman-filter-style smoothing.
"""

import logging
from dataclasses import dataclass, field
from collections import deque
from typing import Optional

import numpy as np
from scipy.optimize import linear_sum_assignment

logger = logging.getLogger(__name__)


@dataclass
class Track:
    """A single tracked object across frames."""
    track_id: int
    bbox: list[float]  # [x1, y1, x2, y2]
    class_id: int
    class_name: str
    confidence: float
    age: int = 0  # frames since creation
    hits: int = 1  # total matched frames
    missed: int = 0  # consecutive missed frames
    history: deque = field(default_factory=lambda: deque(maxlen=60))
    speeds: deque = field(default_factory=lambda: deque(maxlen=30))

    def __post_init__(self):
        center = self.center
        self.history.append(center)

    @property
    def center(self) -> tuple[float, float]:
        """Center point of the bounding box."""
        return (
            (self.bbox[0] + self.bbox[2]) / 2,
            (self.bbox[1] + self.bbox[3]) / 2,
        )

    @property
    def width(self) -> float:
        return self.bbox[2] - self.bbox[0]

    @property
    def height(self) -> float:
        return self.bbox[3] - self.bbox[1]

    @property
    def area(self) -> float:
        return self.width * self.height

    @property
    def avg_speed(self) -> float:
        """Average speed over recent frames (pixels/frame)."""
        if len(self.speeds) == 0:
            return 0.0
        return float(np.mean(list(self.speeds)))

    @property
    def current_speed(self) -> float:
        """Most recent speed measurement."""
        if len(self.speeds) == 0:
            return 0.0
        return float(self.speeds[-1])

    @property
    def direction(self) -> Optional[float]:
        """Direction angle in degrees (0=right, 90=down, etc.)."""
        if len(self.history) < 2:
            return None
        p1 = self.history[-2]
        p2 = self.history[-1]
        dx = p2[0] - p1[0]
        dy = p2[1] - p1[1]
        if abs(dx) < 0.01 and abs(dy) < 0.01:
            return None
        return float(np.degrees(np.arctan2(dy, dx)))

    @property
    def is_stationary(self) -> bool:
        """Check if vehicle has been stationary recently."""
        if len(self.speeds) < 5:
            return False
        recent = list(self.speeds)[-5:]
        return all(s < 2.0 for s in recent)

    def update(self, bbox: list[float], confidence: float):
        """Update track with new detection."""
        old_center = self.center
        self.bbox = bbox
        self.confidence = confidence
        self.hits += 1
        self.missed = 0
        self.age += 1

        new_center = self.center
        speed = np.sqrt(
            (new_center[0] - old_center[0]) ** 2 +
            (new_center[1] - old_center[1]) ** 2
        )
        self.speeds.append(speed)
        self.history.append(new_center)

    def mark_missed(self):
        """Mark track as not detected this frame."""
        self.missed += 1
        self.age += 1

    def to_dict(self) -> dict:
        """Serialize track to dictionary."""
        return {
            "track_id": self.track_id,
            "bbox": [round(c, 1) for c in self.bbox],
            "class_id": self.class_id,
            "class_name": self.class_name,
            "confidence": round(self.confidence, 4),
            "center": [round(c, 1) for c in self.center],
            "speed": round(self.current_speed, 2),
            "avg_speed": round(self.avg_speed, 2),
            "age": self.age,
            "is_stationary": self.is_stationary,
            "direction": round(self.direction, 1) if self.direction is not None else None,
        }


def compute_iou(box1: list[float], box2: list[float]) -> float:
    """Compute IoU between two bounding boxes [x1, y1, x2, y2]."""
    x1 = max(box1[0], box2[0])
    y1 = max(box1[1], box2[1])
    x2 = min(box1[2], box2[2])
    y2 = min(box1[3], box2[3])

    inter_area = max(0, x2 - x1) * max(0, y2 - y1)
    area1 = (box1[2] - box1[0]) * (box1[3] - box1[1])
    area2 = (box2[2] - box2[0]) * (box2[3] - box2[1])
    union_area = area1 + area2 - inter_area

    if union_area <= 0:
        return 0.0
    return inter_area / union_area


def compute_iou_matrix(tracks: list[Track], detections: list[dict]) -> np.ndarray:
    """Compute IoU cost matrix between existing tracks and new detections."""
    n_tracks = len(tracks)
    n_dets = len(detections)
    cost_matrix = np.zeros((n_tracks, n_dets))

    for i, track in enumerate(tracks):
        for j, det in enumerate(detections):
            cost_matrix[i, j] = compute_iou(track.bbox, det["bbox"])

    return cost_matrix


class MultiObjectTracker:
    """
    ByteTrack-inspired multi-object tracker.

    Associates detections to existing tracks using IoU-based matching
    with the Hungarian algorithm. Handles track creation, update, and deletion.
    """

    def __init__(
        self,
        iou_threshold: float = 0.3,
        max_missed: int = 15,
        min_hits: int = 3,
    ):
        self.iou_threshold = iou_threshold
        self.max_missed = max_missed
        self.min_hits = min_hits
        self.tracks: list[Track] = []
        self.next_id = 1
        self.frame_count = 0

    def update(self, detections: list[dict]) -> list[Track]:
        """
        Update tracker with new detections for current frame.

        Args:
            detections: List of detection dicts with keys: bbox, confidence, class_id, class_name

        Returns:
            List of active tracks (confirmed and tentative)
        """
        self.frame_count += 1

        if len(self.tracks) == 0:
            # No existing tracks — create new ones for all detections
            for det in detections:
                self._create_track(det)
            return self.get_active_tracks()

        if len(detections) == 0:
            # No detections — mark all tracks as missed
            for track in self.tracks:
                track.mark_missed()
            self._remove_dead_tracks()
            return self.get_active_tracks()

        # Compute IoU matrix and solve assignment
        iou_matrix = compute_iou_matrix(self.tracks, detections)
        cost_matrix = 1.0 - iou_matrix  # Hungarian minimizes cost

        row_indices, col_indices = linear_sum_assignment(cost_matrix)

        matched_tracks = set()
        matched_dets = set()

        for row, col in zip(row_indices, col_indices):
            if iou_matrix[row, col] >= self.iou_threshold:
                self.tracks[row].update(
                    detections[col]["bbox"],
                    detections[col]["confidence"],
                )
                matched_tracks.add(row)
                matched_dets.add(col)

        # Handle unmatched tracks
        for i, track in enumerate(self.tracks):
            if i not in matched_tracks:
                track.mark_missed()

        # Handle unmatched detections — create new tracks
        for j, det in enumerate(detections):
            if j not in matched_dets:
                self._create_track(det)

        self._remove_dead_tracks()
        return self.get_active_tracks()

    def _create_track(self, detection: dict):
        """Create a new track from a detection."""
        track = Track(
            track_id=self.next_id,
            bbox=detection["bbox"],
            class_id=detection["class_id"],
            class_name=detection["class_name"],
            confidence=detection["confidence"],
        )
        self.tracks.append(track)
        self.next_id += 1

    def _remove_dead_tracks(self):
        """Remove tracks that have been missed for too long."""
        self.tracks = [
            t for t in self.tracks
            if t.missed <= self.max_missed
        ]

    def get_active_tracks(self) -> list[Track]:
        """Get tracks that are confirmed (enough hits) or still tentative."""
        return [t for t in self.tracks if t.hits >= self.min_hits or t.missed == 0]

    def get_confirmed_tracks(self) -> list[Track]:
        """Get only confirmed tracks (with enough hits)."""
        return [t for t in self.tracks if t.hits >= self.min_hits]

    def reset(self):
        """Reset tracker state."""
        self.tracks.clear()
        self.next_id = 1
        self.frame_count = 0
