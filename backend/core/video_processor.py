"""
Video processing module for handling RTSP streams, webcams, and file uploads.

Manages frame extraction, resizing, annotation, and encoding for
both inference and WebSocket streaming.
"""

import logging
import time
import asyncio
from pathlib import Path
from typing import Optional, AsyncGenerator

import cv2
import numpy as np

from config import settings

logger = logging.getLogger(__name__)


class VideoProcessor:
    """
    Handles video input sources and frame processing.

    Supports:
    - Video files (.mp4, .avi, .mkv)
    - Webcam (device index)
    - RTSP streams
    """

    def __init__(
        self,
        source: str | int,
        target_fps: int = 10,
        frame_width: int = 640,
        frame_height: int = 480,
    ):
        self.source = source
        self.target_fps = target_fps
        self.frame_width = frame_width
        self.frame_height = frame_height
        self.cap: Optional[cv2.VideoCapture] = None
        self.is_running = False
        self.frame_count = 0
        self.total_frames = 0
        self.original_fps = 0.0
        self._frame_interval = 1.0 / target_fps

    def open(self) -> bool:
        """Open the video source."""
        try:
            if isinstance(self.source, int):
                self.cap = cv2.VideoCapture(self.source)
            else:
                self.cap = cv2.VideoCapture(str(self.source))

            if not self.cap.isOpened():
                logger.error(f"Failed to open video source: {self.source}")
                return False

            self.original_fps = self.cap.get(cv2.CAP_PROP_FPS) or 30.0
            self.total_frames = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
            self.is_running = True

            logger.info(
                f"Opened video source: {self.source} "
                f"(fps={self.original_fps:.1f}, frames={self.total_frames})"
            )
            return True
        except Exception as e:
            logger.error(f"Error opening video source: {e}")
            return False

    def release(self):
        """Release the video source."""
        self.is_running = False
        if self.cap is not None:
            self.cap.release()
            self.cap = None
        logger.info(f"Released video source: {self.source}")

    def read_frame(self) -> Optional[np.ndarray]:
        """Read and preprocess a single frame."""
        if self.cap is None or not self.cap.isOpened():
            return None

        ret, frame = self.cap.read()
        if not ret:
            self.is_running = False
            return None

        self.frame_count += 1

        # Resize frame
        frame = cv2.resize(frame, (self.frame_width, self.frame_height))
        return frame

    async def frame_generator(self) -> AsyncGenerator[tuple[np.ndarray, int], None]:
        """
        Async generator that yields frames at the target FPS.

        Yields:
            Tuple of (frame, frame_number)
        """
        if not self.open():
            return

        # Calculate frame skip based on target vs original FPS
        skip_ratio = max(1, int(self.original_fps / self.target_fps))

        try:
            while self.is_running:
                # Skip frames to match target FPS
                for _ in range(skip_ratio - 1):
                    if self.cap is not None:
                        self.cap.grab()

                frame = self.read_frame()
                if frame is None:
                    break

                yield frame, self.frame_count

                # Sleep to maintain timing
                await asyncio.sleep(self._frame_interval)

        finally:
            self.release()

    @property
    def progress(self) -> float:
        """Get processing progress as a percentage."""
        if self.total_frames <= 0:
            return 0.0
        return min(100.0, (self.frame_count / self.total_frames) * 100)

    @staticmethod
    def annotate_frame(
        frame: np.ndarray,
        detections: list[dict] = None,
        tracks: list[dict] = None,
        incidents: list[dict] = None,
    ) -> np.ndarray:
        """
        Draw annotations on a frame.

        Args:
            frame: BGR image
            detections: Raw detection results
            tracks: Tracked object data
            incidents: Detected incidents

        Returns:
            Annotated frame
        """
        annotated = frame.copy()

        # Draw tracked objects
        if tracks:
            for track in tracks:
                bbox = track.get("bbox", [])
                if len(bbox) != 4:
                    continue

                x1, y1, x2, y2 = [int(c) for c in bbox]
                class_name = track.get("class_name", "")
                track_id = track.get("track_id", 0)
                speed = track.get("speed", 0)
                confidence = track.get("confidence", 0)

                # Color based on class
                colors = {
                    "car": (255, 200, 50),      # Light blue
                    "truck": (50, 200, 255),     # Orange
                    "bus": (50, 255, 50),        # Green
                    "motorcycle": (200, 50, 255), # Pink
                    "person": (100, 255, 255),   # Yellow
                    "bicycle": (255, 100, 100),  # Light blue
                }
                color = colors.get(class_name, (200, 200, 200))

                # Bounding box
                cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)

                # Label
                label = f"#{track_id} {class_name} {confidence:.0%}"
                label_size, _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
                cv2.rectangle(
                    annotated,
                    (x1, y1 - label_size[1] - 8),
                    (x1 + label_size[0] + 4, y1),
                    color,
                    -1,
                )
                cv2.putText(
                    annotated, label, (x1 + 2, y1 - 4),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1,
                )

                # Speed indicator
                if speed > 0:
                    speed_label = f"spd: {speed:.1f}"
                    cv2.putText(
                        annotated, speed_label, (x1, y2 + 15),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1,
                    )

        # Draw incident markers
        if incidents:
            for incident in incidents:
                bboxes = incident.get("bounding_boxes", [])
                inc_type = incident.get("incident_type", "unknown")

                for bbox in bboxes:
                    if len(bbox) != 4:
                        continue
                    x1, y1, x2, y2 = [int(c) for c in bbox]

                    # Red flashing border for incidents
                    cv2.rectangle(annotated, (x1 - 3, y1 - 3), (x2 + 3, y2 + 3), (0, 0, 255), 3)

                    # Incident label
                    alert_label = f"⚠ {inc_type.upper()}"
                    label_size, _ = cv2.getTextSize(alert_label, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)
                    cv2.rectangle(
                        annotated,
                        (x1, y1 - label_size[1] - 30),
                        (x1 + label_size[0] + 8, y1 - 12),
                        (0, 0, 200),
                        -1,
                    )
                    cv2.putText(
                        annotated, alert_label, (x1 + 4, y1 - 16),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2,
                    )

        # Draw frame info overlay
        info_text = f"Frame: {0} | Objects: {len(tracks or [])}"
        cv2.putText(
            annotated, info_text, (10, 25),
            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 1,
        )

        return annotated

    @staticmethod
    def frame_to_jpeg(frame: np.ndarray, quality: int = 80) -> bytes:
        """Encode frame as JPEG bytes."""
        encode_params = [cv2.IMWRITE_JPEG_QUALITY, quality]
        _, buffer = cv2.imencode('.jpg', frame, encode_params)
        return buffer.tobytes()

    @staticmethod
    def save_frame(frame: np.ndarray, path: str | Path) -> bool:
        """Save a frame to disk."""
        try:
            cv2.imwrite(str(path), frame)
            return True
        except Exception as e:
            logger.error(f"Failed to save frame: {e}")
            return False
