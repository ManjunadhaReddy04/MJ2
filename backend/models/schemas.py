"""Pydantic schemas for API request/response validation."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


# ─── Video Schemas ────────────────────────────────────────────────────────────

class VideoSourceCreate(BaseModel):
    name: str = Field(..., description="Name for the video source")
    source_type: str = Field(..., description="Type: rtsp, file, or webcam")
    source_url: str = Field("", description="URL or file path")


class VideoSourceResponse(BaseModel):
    id: str
    name: str
    source_type: str
    source_url: str
    status: str
    total_frames: int
    processed_frames: int
    fps: float
    created_at: datetime

    class Config:
        from_attributes = True


# ─── Incident Schemas ─────────────────────────────────────────────────────────

class IncidentResponse(BaseModel):
    id: str
    incident_type: str
    severity: str
    confidence: float
    timestamp: datetime
    frame_number: int
    bounding_boxes: dict
    vehicle_count: int
    status: str
    video_source_id: Optional[str] = None
    thumbnail_path: Optional[str] = None
    description: Optional[str] = None
    location: Optional[str] = None
    resolved_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


class IncidentUpdate(BaseModel):
    status: Optional[str] = None
    severity: Optional[str] = None
    description: Optional[str] = None
    location: Optional[str] = None


class IncidentCreate(BaseModel):
    incident_type: str
    severity: str = "low"
    confidence: float = 0.0
    frame_number: int = 0
    bounding_boxes: dict = {}
    vehicle_count: int = 0
    video_source_id: Optional[str] = None
    description: Optional[str] = None
    location: Optional[str] = None


# ─── Alert Schemas ─────────────────────────────────────────────────────────────

class AlertResponse(BaseModel):
    id: str
    incident_id: str
    alert_type: str
    message: str
    dispatched_at: datetime
    acknowledged: bool
    acknowledged_by: Optional[str] = None
    acknowledged_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class AlertAcknowledge(BaseModel):
    acknowledged_by: str = Field(..., description="User acknowledging the alert")


# ─── Dashboard Schemas ────────────────────────────────────────────────────────

class DashboardSummary(BaseModel):
    total_incidents: int = 0
    active_incidents: int = 0
    resolved_incidents: int = 0
    false_positives: int = 0
    avg_confidence: float = 0.0
    high_severity_count: int = 0
    active_sources: int = 0


class SeverityDistribution(BaseModel):
    low: int = 0
    medium: int = 0
    high: int = 0
    critical: int = 0


class TimelineEntry(BaseModel):
    timestamp: datetime
    incident_type: str
    severity: str
    confidence: float
    id: str


# ─── Detection Event Schemas ──────────────────────────────────────────────────

class DetectionResult(BaseModel):
    """Result from a single frame detection."""
    frame_number: int
    timestamp: float
    detections: list[dict] = []
    tracks: list[dict] = []
    incidents: list[dict] = []


class ProcessingStatus(BaseModel):
    """Status of video processing."""
    source_id: str
    status: str
    processed_frames: int
    total_frames: int
    fps: float
    active_tracks: int
    incidents_detected: int
