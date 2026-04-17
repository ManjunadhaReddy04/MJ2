"""Report generation endpoints."""

import logging
import uuid
from pathlib import Path
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from models.database import get_db
from models.orm import Incident
from config import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/reports", tags=["Reports"])


@router.get("/generate/{incident_id}")
async def generate_report(
    incident_id: str,
    db: Session = Depends(get_db),
):
    """Generate a PDF report for an incident."""
    result = db.execute(select(Incident).where(Incident.id == incident_id))
    incident = result.scalar_one_or_none()
    if not incident:
        raise HTTPException(404, "Incident not found")

    try:
        report_path = _generate_pdf_report(incident)
        return {
            "message": "Report generated",
            "report_id": Path(report_path).stem,
            "download_url": f"/api/reports/download/{Path(report_path).stem}",
        }
    except Exception as e:
        logger.error(f"Report generation failed: {e}")
        raise HTTPException(500, f"Report generation failed: {e}")


@router.get("/download/{report_id}")
async def download_report(report_id: str):
    """Download a generated PDF report."""
    report_path = settings.REPORTS_DIR / f"{report_id}.pdf"
    if not report_path.exists():
        raise HTTPException(404, "Report not found")

    return FileResponse(
        path=str(report_path),
        filename=f"incident_report_{report_id}.pdf",
        media_type="application/pdf",
    )


@router.get("")
async def list_reports():
    """List all generated reports."""
    reports = []
    if settings.REPORTS_DIR.exists():
        for f in settings.REPORTS_DIR.glob("*.pdf"):
            reports.append({
                "report_id": f.stem,
                "filename": f.name,
                "size_bytes": f.stat().st_size,
                "created_at": datetime.fromtimestamp(f.stat().st_ctime).isoformat(),
                "download_url": f"/api/reports/download/{f.stem}",
            })

    reports.sort(key=lambda x: x["created_at"], reverse=True)
    return {"reports": reports, "count": len(reports)}


def _generate_pdf_report(incident) -> str:
    """Generate a PDF report for an incident using ReportLab."""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.lib.colors import HexColor
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

    report_id = str(uuid.uuid4())[:12]
    report_path = settings.REPORTS_DIR / f"{report_id}.pdf"

    doc = SimpleDocTemplate(str(report_path), pagesize=A4)
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        'CustomTitle', parent=styles['Title'], fontSize=24,
        textColor=HexColor('#1a1a2e'), spaceAfter=20,
    )
    heading_style = ParagraphStyle(
        'CustomHeading', parent=styles['Heading2'],
        textColor=HexColor('#16213e'), spaceAfter=10,
    )

    story = []
    story.append(Paragraph("Traffic Incident Report", title_style))
    story.append(Spacer(1, 20))

    data = [
        ["Field", "Value"],
        ["Incident ID", str(incident.id)],
        ["Type", str(incident.incident_type)],
        ["Severity", str(incident.severity).upper()],
        ["Status", str(incident.status)],
        ["Confidence", f"{incident.confidence:.1%}"],
        ["Vehicle Count", str(incident.vehicle_count)],
        ["Timestamp", str(incident.timestamp)],
        ["Created At", str(incident.created_at)],
    ]

    if incident.description:
        data.append(["Description", str(incident.description)])
    if incident.location:
        data.append(["Location", str(incident.location)])
    if incident.resolved_at:
        data.append(["Resolved At", str(incident.resolved_at)])

    table = Table(data, colWidths=[2 * inch, 4 * inch])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), HexColor('#1a1a2e')),
        ('TEXTCOLOR', (0, 0), (-1, 0), HexColor('#ffffff')),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), HexColor('#f0f0f5')),
        ('GRID', (0, 0), (-1, -1), 1, HexColor('#cccccc')),
        ('FONTSIZE', (0, 1), (-1, -1), 10),
        ('TOPPADDING', (0, 1), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 8),
    ]))
    story.append(table)
    story.append(Spacer(1, 30))

    story.append(Paragraph("Detection Data", heading_style))
    if incident.bounding_boxes:
        bbox_text = str(incident.bounding_boxes)
        story.append(Paragraph(f"Bounding Boxes: {bbox_text}", styles['Normal']))
    story.append(Spacer(1, 20))

    story.append(Paragraph(
        f"Generated on {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')} | "
        f"AI Traffic Incident Detection System v1.0",
        ParagraphStyle('Footer', parent=styles['Normal'], fontSize=8, textColor=HexColor('#888888')),
    ))

    doc.build(story)
    logger.info(f"PDF report generated: {report_path}")
    return str(report_path)
