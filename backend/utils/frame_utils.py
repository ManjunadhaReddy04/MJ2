"""Frame manipulation utility functions."""

import cv2
import numpy as np
from pathlib import Path


def resize_frame(frame: np.ndarray, width: int = 640, height: int = 480) -> np.ndarray:
    """Resize frame to target dimensions."""
    return cv2.resize(frame, (width, height), interpolation=cv2.INTER_LINEAR)


def crop_region(frame: np.ndarray, bbox: list[float]) -> np.ndarray:
    """Crop a region from a frame given a bounding box [x1, y1, x2, y2]."""
    x1, y1, x2, y2 = [int(c) for c in bbox]
    h, w = frame.shape[:2]
    x1, y1 = max(0, x1), max(0, y1)
    x2, y2 = min(w, x2), min(h, y2)
    return frame[y1:y2, x1:x2]


def frame_to_base64(frame: np.ndarray, quality: int = 80) -> str:
    """Convert frame to base64-encoded JPEG string."""
    import base64
    _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, quality])
    return base64.b64encode(buffer).decode('utf-8')


def save_thumbnail(frame: np.ndarray, path: str | Path, size: tuple[int, int] = (320, 240)) -> bool:
    """Save a thumbnail-sized version of a frame."""
    try:
        thumb = cv2.resize(frame, size)
        cv2.imwrite(str(path), thumb)
        return True
    except Exception:
        return False


def compute_frame_difference(frame1: np.ndarray, frame2: np.ndarray) -> float:
    """Compute normalized pixel difference between two frames."""
    if frame1.shape != frame2.shape:
        frame2 = cv2.resize(frame2, (frame1.shape[1], frame1.shape[0]))

    diff = cv2.absdiff(frame1, frame2)
    gray_diff = cv2.cvtColor(diff, cv2.COLOR_BGR2GRAY) if len(diff.shape) == 3 else diff
    return float(np.mean(gray_diff)) / 255.0
