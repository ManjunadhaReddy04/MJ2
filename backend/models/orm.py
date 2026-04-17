"""SQLAlchemy ORM models for the traffic incident system."""

import uuid
import enum
from datetime import datetime

from sqlalchemy import String, Float, Integer, Boolean, Text, DateTime, Enum, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.database import Base


# ─── Enums ────────────────────────────────────────────────────────────────────

class IncidentType(str, enum.Enum):
    ACCIDENT = "accident"
    COLLISION = "collision"
    VEHICLE_BREAKDOWN = "vehicle_breakdown"
    CONGESTION = "congestion"
    PEDESTRIAN_INCIDENT = "pedestrian_incident"
    WRONG_WAY = "wrong_way"
    FIRE = "fire"
    UNKNOWN = "unknown"


class SeverityLevel(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class IncidentStatus(str, enum.Enum):
    ACTIVE = "active"
    RESOLVED = "resolved"
    FALSE_POSITIVE = "false_positive"


class AlertType(str, enum.Enum):
    DASHBOARD = "dashboard"
    WEBHOOK = "webhook"
    EMAIL = "email"
    SMS = "sms"


class SourceType(str, enum.Enum):
    RTSP = "rtsp"
    FILE = "file"
    WEBCAM = "webcam"


class SourceStatus(str, enum.Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    ERROR = "error"


# ─── Models ───────────────────────────────────────────────────────────────────

class Incident(Base):
    """A detected traffic incident."""
    __tablename__ = "incidents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    incident_type: Mapped[str] = mapped_column(Enum(IncidentType), default=IncidentType.UNKNOWN)
    severity: Mapped[str] = mapped_column(Enum(SeverityLevel), default=SeverityLevel.LOW)
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    frame_number: Mapped[int] = mapped_column(Integer, default=0)
    bounding_boxes: Mapped[dict] = mapped_column(JSON, default=dict)
    vehicle_count: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(Enum(IncidentStatus), default=IncidentStatus.ACTIVE)
    video_source_id: Mapped[str] = mapped_column(String(36), ForeignKey("video_sources.id"), nullable=True)
    thumbnail_path: Mapped[str] = mapped_column(String(500), nullable=True)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    location: Mapped[str] = mapped_column(String(200), nullable=True)
    resolved_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    alerts: Mapped[list["Alert"]] = relationship(back_populates="incident", cascade="all, delete-orphan")
    video_source: Mapped["VideoSource"] = relationship(back_populates="incidents")


class Alert(Base):
    """An alert dispatched for an incident."""
    __tablename__ = "alerts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    incident_id: Mapped[str] = mapped_column(String(36), ForeignKey("incidents.id"))
    alert_type: Mapped[str] = mapped_column(Enum(AlertType), default=AlertType.DASHBOARD)
    message: Mapped[str] = mapped_column(Text, default="")
    dispatched_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    acknowledged: Mapped[bool] = mapped_column(Boolean, default=False)
    acknowledged_by: Mapped[str] = mapped_column(String(100), nullable=True)
    acknowledged_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)

    # Relationships
    incident: Mapped["Incident"] = relationship(back_populates="alerts")


class VideoSource(Base):
    """A video input source (RTSP stream, uploaded file, or webcam)."""
    __tablename__ = "video_sources"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(200), default="")
    source_type: Mapped[str] = mapped_column(Enum(SourceType), default=SourceType.FILE)
    source_url: Mapped[str] = mapped_column(String(500), default="")
    status: Mapped[str] = mapped_column(Enum(SourceStatus), default=SourceStatus.INACTIVE)
    total_frames: Mapped[int] = mapped_column(Integer, default=0)
    processed_frames: Mapped[int] = mapped_column(Integer, default=0)
    fps: Mapped[float] = mapped_column(Float, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    incidents: Mapped[list["Incident"]] = relationship(back_populates="video_source")
