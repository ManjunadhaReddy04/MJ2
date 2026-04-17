"""Incident CRUD endpoints."""

import logging
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, desc
from sqlalchemy.orm import Session

from models.database import get_db
from models.orm import Incident, IncidentStatus
from models.schemas import IncidentResponse, IncidentUpdate

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/incidents", tags=["Incidents"])


@router.get("", response_model=dict)
async def list_incidents(
    db: Session = Depends(get_db),
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    status: Optional[str] = None,
    severity: Optional[str] = None,
    incident_type: Optional[str] = None,
    sort_by: str = "created_at",
    sort_order: str = "desc",
):
    """List incidents with pagination and filtering."""
    query = select(Incident)

    if status:
        query = query.where(Incident.status == status)
    if severity:
        query = query.where(Incident.severity == severity)
    if incident_type:
        query = query.where(Incident.incident_type == incident_type)

    count_query = select(func.count()).select_from(query.subquery())
    total = db.execute(count_query).scalar() or 0

    if sort_order == "desc":
        query = query.order_by(desc(getattr(Incident, sort_by, Incident.created_at)))
    else:
        query = query.order_by(getattr(Incident, sort_by, Incident.created_at))

    offset = (page - 1) * per_page
    query = query.offset(offset).limit(per_page)

    result = db.execute(query)
    incidents = result.scalars().all()

    return {
        "incidents": [IncidentResponse.model_validate(i) for i in incidents],
        "total": total,
        "page": page,
        "per_page": per_page,
        "pages": (total + per_page - 1) // per_page,
    }


@router.get("/stats")
async def get_incident_stats(db: Session = Depends(get_db)):
    """Get aggregate incident statistics."""
    status_query = select(
        Incident.status, func.count(Incident.id).label("count")
    ).group_by(Incident.status)
    status_result = db.execute(status_query)
    status_counts = {row.status: row.count for row in status_result}

    severity_query = select(
        Incident.severity, func.count(Incident.id).label("count")
    ).group_by(Incident.severity)
    severity_result = db.execute(severity_query)
    severity_counts = {row.severity: row.count for row in severity_result}

    type_query = select(
        Incident.incident_type, func.count(Incident.id).label("count")
    ).group_by(Incident.incident_type)
    type_result = db.execute(type_query)
    type_counts = {row.incident_type: row.count for row in type_result}

    avg_conf_result = db.execute(select(func.avg(Incident.confidence)))
    avg_confidence = avg_conf_result.scalar() or 0.0

    total = sum(status_counts.values())

    return {
        "total": total,
        "by_status": status_counts,
        "by_severity": severity_counts,
        "by_type": type_counts,
        "avg_confidence": round(float(avg_confidence), 3),
    }


@router.get("/{incident_id}", response_model=IncidentResponse)
async def get_incident(incident_id: str, db: Session = Depends(get_db)):
    """Get a single incident by ID."""
    result = db.execute(select(Incident).where(Incident.id == incident_id))
    incident = result.scalar_one_or_none()
    if not incident:
        raise HTTPException(404, "Incident not found")
    return IncidentResponse.model_validate(incident)


@router.patch("/{incident_id}", response_model=IncidentResponse)
async def update_incident(
    incident_id: str,
    update: IncidentUpdate,
    db: Session = Depends(get_db),
):
    """Update an incident."""
    result = db.execute(select(Incident).where(Incident.id == incident_id))
    incident = result.scalar_one_or_none()
    if not incident:
        raise HTTPException(404, "Incident not found")

    update_data = update.model_dump(exclude_unset=True)
    if "status" in update_data and update_data["status"] == "resolved":
        incident.resolved_at = datetime.utcnow()

    for key, value in update_data.items():
        setattr(incident, key, value)

    db.flush()
    return IncidentResponse.model_validate(incident)


@router.delete("/{incident_id}")
async def delete_incident(incident_id: str, db: Session = Depends(get_db)):
    """Delete an incident."""
    result = db.execute(select(Incident).where(Incident.id == incident_id))
    incident = result.scalar_one_or_none()
    if not incident:
        raise HTTPException(404, "Incident not found")
    db.delete(incident)
    return {"message": "Incident deleted", "id": incident_id}
