"""
AI-Driven Multi-Agent Traffic Incident Detection & Management System

Main FastAPI application entry point.
"""

import logging
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse

# Ensure backend directory is in path
sys.path.insert(0, str(Path(__file__).parent))

from config import settings
from models.database import init_db, close_db
from agents.event_bus import EventBus
from agents.detection_agent import DetectionAgent
from agents.classification_agent import ClassificationAgent
from agents.severity_agent import SeverityAgent
from agents.alert_agent import AlertAgent
from agents.rerouting_agent import ReroutingAgent
from services.incident_service import IncidentService
from models.database import SessionLocal

# API routes
from api.routes import video, incidents, dashboard, alerts, reports
from api import websocket

# ─── Logging ──────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s │ %(levelname)-8s │ %(name)-25s │ %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

# ─── Agent Instances ──────────────────────────────────────────────────────────

detection_agent = DetectionAgent()
classification_agent = ClassificationAgent()
severity_agent = SeverityAgent()
alert_agent = AlertAgent()
rerouting_agent = ReroutingAgent()


# ─── Application Lifecycle ────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown lifecycle."""
    logger.info("=" * 60)
    logger.info(f"  {settings.APP_NAME} v{settings.APP_VERSION}")
    logger.info("=" * 60)

    # Initialize database
    await init_db()
    logger.info("✓ Database initialized")

    # Start event bus
    event_bus = EventBus.get_instance()
    event_bus.start()
    logger.info("✓ Event bus started")

    # Register agents
    detection_agent.register()
    classification_agent.register()
    severity_agent.register()
    alert_agent.register()
    rerouting_agent.register()
    logger.info("✓ All agents registered")

    # Start incident service (persists events to DB)
    incident_service = IncidentService(SessionLocal)
    logger.info("✓ Incident service initialized")

    logger.info(f"✓ Server ready at http://{settings.HOST}:{settings.PORT}")
    logger.info(f"✓ API docs at http://{settings.HOST}:{settings.PORT}/docs")
    logger.info("=" * 60)

    yield

    # Shutdown
    logger.info("Shutting down...")
    event_bus.stop()
    detection_agent.unregister()
    classification_agent.unregister()
    severity_agent.unregister()
    alert_agent.unregister()
    rerouting_agent.unregister()
    await close_db()
    logger.info("Shutdown complete")


# ─── FastAPI App ──────────────────────────────────────────────────────────────

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI-powered traffic incident detection using multi-agent architecture with YOLOv8 and ByteTrack",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files for uploaded data
data_dir = settings.BASE_DIR / "data"
data_dir.mkdir(exist_ok=True)
app.mount("/data", StaticFiles(directory=str(data_dir)), name="data")

# ─── Register Routes ─────────────────────────────────────────────────────────

app.include_router(video.router)
app.include_router(incidents.router)
app.include_router(dashboard.router)
app.include_router(alerts.router)
app.include_router(reports.router)
app.include_router(websocket.router)


# ─── Root & Health Endpoints ──────────────────────────────────────────────────

@app.get("/", tags=["Health"])
async def root():
    """Root endpoint with system info."""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "docs": "/docs",
        "agents": {
            "detection": detection_agent.status,
            "classification": classification_agent.status,
            "severity": severity_agent.status,
            "alert": alert_agent.status,
            "rerouting": rerouting_agent.status,
        },
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint."""
    event_bus = EventBus.get_instance()
    return {
        "status": "healthy",
        "event_bus": event_bus.stats,
        "agents_active": sum(1 for a in [
            detection_agent, classification_agent,
            severity_agent, alert_agent, rerouting_agent
        ] if a.is_active),
    }


@app.get("/api/agents/status", tags=["Agents"])
async def agent_status():
    """Get status of all agents."""
    return {
        "agents": [
            detection_agent.status,
            classification_agent.status,
            severity_agent.status,
            alert_agent.status,
            rerouting_agent.status,
        ],
        "event_bus": EventBus.get_instance().stats,
    }


# ─── Run ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level="info",
    )
