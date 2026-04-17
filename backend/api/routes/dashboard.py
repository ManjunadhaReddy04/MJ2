"""Dashboard statistics endpoints."""

import logging
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func, desc
from sqlalchemy.orm import Session

from models.database import get_db
from models.orm import Incident, Alert, VideoSource, IncidentStatus, SeverityLevel
from models.schemas import DashboardSummary, SeverityDistribution

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/summary", response_model=DashboardSummary)
async def get_dashboard_summary(db: Session = Depends(get_db)):
    """Get overall dashboard summary statistics."""
    total = db.execute(select(func.count(Incident.id))).scalar() or 0
    active = db.execute(
        select(func.count(Incident.id)).where(Incident.status == IncidentStatus.ACTIVE)
    ).scalar() or 0
    resolved = db.execute(
        select(func.count(Incident.id)).where(Incident.status == IncidentStatus.RESOLVED)
    ).scalar() or 0
    false_positives = db.execute(
        select(func.count(Incident.id)).where(Incident.status == IncidentStatus.FALSE_POSITIVE)
    ).scalar() or 0
    avg_conf = db.execute(select(func.avg(Incident.confidence))).scalar() or 0.0
    high_severity = db.execute(
        select(func.count(Incident.id)).where(
            Incident.severity.in_([SeverityLevel.HIGH, SeverityLevel.CRITICAL])
        )
    ).scalar() or 0
    active_sources = db.execute(
        select(func.count(VideoSource.id)).where(VideoSource.status == "active")
    ).scalar() or 0

    return DashboardSummary(
        total_incidents=total,
        active_incidents=active,
        resolved_incidents=resolved,
        false_positives=false_positives,
        avg_confidence=round(float(avg_conf), 3),
        high_severity_count=high_severity,
        active_sources=active_sources,
    )


@router.get("/severity-distribution", response_model=SeverityDistribution)
async def get_severity_distribution(db: Session = Depends(get_db)):
    """Get incident count by severity level."""
    query = select(
        Incident.severity, func.count(Incident.id).label("count")
    ).group_by(Incident.severity)
    result = db.execute(query)
    dist = {row.severity: row.count for row in result}

    return SeverityDistribution(
        low=dist.get("low", 0),
        medium=dist.get("medium", 0),
        high=dist.get("high", 0),
        critical=dist.get("critical", 0),
    )


@router.get("/timeline")
async def get_incident_timeline(
    db: Session = Depends(get_db),
    hours: int = Query(24, ge=1, le=168),
    limit: int = Query(50, ge=1, le=200),
):
    """Get incident timeline for the specified time window."""
    cutoff = datetime.utcnow() - timedelta(hours=hours)
    query = (
        select(Incident)
        .where(Incident.created_at >= cutoff)
        .order_by(desc(Incident.created_at))
        .limit(limit)
    )
    result = db.execute(query)
    incidents = result.scalars().all()

    return {
        "timeline": [
            {
                "id": inc.id,
                "timestamp": inc.created_at.isoformat(),
                "incident_type": inc.incident_type,
                "severity": inc.severity,
                "confidence": inc.confidence,
                "status": inc.status,
                "description": inc.description,
                "vehicle_count": inc.vehicle_count,
            }
            for inc in incidents
        ],
        "count": len(incidents),
        "hours": hours,
    }


@router.get("/heatmap")
async def get_incident_heatmap(db: Session = Depends(get_db)):
    """Get incident location data for heatmap visualization."""
    query = (
        select(Incident)
        .where(Incident.location.isnot(None))
        .order_by(desc(Incident.created_at))
        .limit(500)
    )
    result = db.execute(query)
    incidents = result.scalars().all()

    return {
        "points": [
            {
                "id": inc.id,
                "location": inc.location,
                "severity": inc.severity,
                "incident_type": inc.incident_type,
                "timestamp": inc.created_at.isoformat(),
            }
            for inc in incidents
        ],
        "count": len(incidents),
    }


@router.get("/recent-alerts")
async def get_recent_alerts(
    db: Session = Depends(get_db),
    limit: int = Query(20, ge=1, le=100),
):
    """Get most recent alerts."""
    query = select(Alert).order_by(desc(Alert.dispatched_at)).limit(limit)
    result = db.execute(query)
    alerts = result.scalars().all()

    return {
        "alerts": [
            {
                "id": alert.id,
                "incident_id": alert.incident_id,
                "alert_type": alert.alert_type,
                "message": alert.message,
                "dispatched_at": alert.dispatched_at.isoformat(),
                "acknowledged": alert.acknowledged,
            }
            for alert in alerts
        ],
        "count": len(alerts),
    }
