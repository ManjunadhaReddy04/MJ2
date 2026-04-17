"""Alert management endpoints."""

import logging
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, desc
from sqlalchemy.orm import Session

from models.database import get_db
from models.orm import Alert
from models.schemas import AlertResponse, AlertAcknowledge

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/alerts", tags=["Alerts"])


@router.get("", response_model=dict)
async def list_alerts(
    db: Session = Depends(get_db),
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    acknowledged: bool = None,
):
    """List all alerts with pagination."""
    query = select(Alert)
    if acknowledged is not None:
        query = query.where(Alert.acknowledged == acknowledged)

    count_query = select(func.count()).select_from(query.subquery())
    total = db.execute(count_query).scalar() or 0

    query = query.order_by(desc(Alert.dispatched_at))
    offset = (page - 1) * per_page
    query = query.offset(offset).limit(per_page)

    result = db.execute(query)
    alerts = result.scalars().all()

    return {
        "alerts": [AlertResponse.model_validate(a) for a in alerts],
        "total": total,
        "page": page,
        "per_page": per_page,
    }


@router.patch("/{alert_id}/acknowledge")
async def acknowledge_alert(
    alert_id: str,
    ack: AlertAcknowledge,
    db: Session = Depends(get_db),
):
    """Acknowledge an alert."""
    result = db.execute(select(Alert).where(Alert.id == alert_id))
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(404, "Alert not found")

    alert.acknowledged = True
    alert.acknowledged_by = ack.acknowledged_by
    alert.acknowledged_at = datetime.utcnow()

    db.flush()
    return {"message": "Alert acknowledged", "id": alert_id}
