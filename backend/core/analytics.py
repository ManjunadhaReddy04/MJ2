"""
Speed, trajectory, and overlap analytics utilities.
Provides helper functions for motion analysis on tracked objects.
"""

import numpy as np
from typing import Optional


def calculate_speed_pixels(
    pos1: tuple[float, float],
    pos2: tuple[float, float],
    dt: float = 1.0,
) -> float:
    """Calculate speed in pixels per second between two positions."""
    dx = pos2[0] - pos1[0]
    dy = pos2[1] - pos1[1]
    distance = np.sqrt(dx ** 2 + dy ** 2)
    return distance / dt if dt > 0 else 0.0


def calculate_direction_change(
    history: list[tuple[float, float]],
    window: int = 5,
) -> Optional[float]:
    """
    Calculate the maximum direction change over a sliding window.

    Returns the max angular change in degrees, or None if insufficient data.
    """
    if len(history) < window + 1:
        return None

    directions = []
    for i in range(1, len(history)):
        dx = history[i][0] - history[i - 1][0]
        dy = history[i][1] - history[i - 1][1]
        if abs(dx) > 0.1 or abs(dy) > 0.1:
            directions.append(np.degrees(np.arctan2(dy, dx)))

    if len(directions) < 2:
        return None

    max_change = 0.0
    for i in range(1, len(directions)):
        change = abs(directions[i] - directions[i - 1])
        if change > 180:
            change = 360 - change
        max_change = max(max_change, change)

    return max_change


def estimate_traffic_flow_speed(speeds: list[float]) -> float:
    """Estimate average traffic flow speed from a list of vehicle speeds."""
    if not speeds:
        return 0.0
    # Use median to be robust against outliers
    return float(np.median(speeds))


def calculate_overlap_area(box1: list[float], box2: list[float]) -> float:
    """Calculate the overlap area between two bounding boxes."""
    x1 = max(box1[0], box2[0])
    y1 = max(box1[1], box2[1])
    x2 = min(box1[2], box2[2])
    y2 = min(box1[3], box2[3])

    if x2 <= x1 or y2 <= y1:
        return 0.0

    return (x2 - x1) * (y2 - y1)


def calculate_density(
    track_count: int,
    frame_area: float,
) -> float:
    """Calculate vehicle density (vehicles per unit area)."""
    if frame_area <= 0:
        return 0.0
    return track_count / frame_area


def smooth_speeds(speeds: list[float], window: int = 5) -> list[float]:
    """Apply moving average smoothing to speed measurements."""
    if len(speeds) < window:
        return speeds
    kernel = np.ones(window) / window
    smoothed = np.convolve(speeds, kernel, mode='valid')
    return smoothed.tolist()
