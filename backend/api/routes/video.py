"""Video upload and stream management endpoints."""

import uuid
import logging
import asyncio
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse

from config import settings
from models.schemas import VideoSourceCreate, VideoSourceResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/video", tags=["Video"])

# In-memory storage for active video processing tasks
active_processors: dict[str, dict] = {}


@router.post("/upload", response_model=dict)
async def upload_video(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    name: str = "",
):
    """Upload a video file for processing."""
    # Validate file type
    allowed_extensions = {".mp4", ".avi", ".mkv", ".mov", ".wmv"}
    file_ext = Path(file.filename).suffix.lower()
    if file_ext not in allowed_extensions:
        raise HTTPException(400, f"Unsupported file type: {file_ext}")

    # Save file
    source_id = str(uuid.uuid4())
    file_path = settings.UPLOAD_DIR / f"{source_id}{file_ext}"

    try:
        content = await file.read()
        with open(file_path, "wb") as f:
            f.write(content)
    except Exception as e:
        raise HTTPException(500, f"Failed to save file: {e}")

    source_name = name or file.filename

    # Start background processing
    background_tasks.add_task(process_video_file, source_id, str(file_path), source_name)

    return {
        "source_id": source_id,
        "filename": file.filename,
        "file_path": str(file_path),
        "name": source_name,
        "status": "processing",
        "message": "Video uploaded and processing started",
    }


@router.post("/stream")
async def start_stream(
    source: VideoSourceCreate,
    background_tasks: BackgroundTasks,
):
    """Start processing an RTSP stream or webcam."""
    source_id = str(uuid.uuid4())

    if source.source_type == "webcam":
        source_url = "0"  # Default webcam
    else:
        source_url = source.source_url

    background_tasks.add_task(
        process_video_file, source_id, source_url, source.name
    )

    return {
        "source_id": source_id,
        "name": source.name,
        "source_type": source.source_type,
        "status": "starting",
    }


@router.get("/sources")
async def list_sources():
    """List all active and recent video sources."""
    return {
        "sources": list(active_processors.values()),
        "count": len(active_processors),
    }


@router.get("/sources/{source_id}")
async def get_source(source_id: str):
    """Get status of a specific video source."""
    if source_id not in active_processors:
        raise HTTPException(404, "Video source not found")
    return active_processors[source_id]


@router.delete("/sources/{source_id}")
async def stop_source(source_id: str):
    """Stop processing a video source."""
    if source_id in active_processors:
        active_processors[source_id]["status"] = "stopped"
        return {"message": "Video source stopped", "source_id": source_id}
    raise HTTPException(404, "Video source not found")


async def process_video_file(source_id: str, file_path: str, name: str):
    """Background task to process a video file through the detection pipeline."""
    from core.video_processor import VideoProcessor
    from agents.event_bus import EventBus, Event, EventType

    logger.info(f"Starting video processing: {name} ({source_id})")

    # Register processor
    active_processors[source_id] = {
        "source_id": source_id,
        "name": name,
        "file_path": file_path,
        "status": "processing",
        "processed_frames": 0,
        "total_frames": 0,
        "fps": 0.0,
        "incidents_detected": 0,
    }

    try:
        # Handle webcam (integer index)
        source = int(file_path) if file_path.isdigit() else file_path

        processor = VideoProcessor(
            source=source,
            target_fps=settings.PROCESSING_FPS,
            frame_width=settings.FRAME_WIDTH,
            frame_height=settings.FRAME_HEIGHT,
        )

        event_bus = EventBus.get_instance()

        async for frame, frame_number in processor.frame_generator():
            # Check if stopped
            if active_processors.get(source_id, {}).get("status") == "stopped":
                break

            # Publish frame to event bus for detection agent
            await event_bus.publish(Event(
                type=EventType.FRAME_READY,
                data={
                    "frame": frame,
                    "frame_number": frame_number,
                    "source_id": source_id,
                },
                source="video_processor",
            ))

            # Update progress
            active_processors[source_id].update({
                "processed_frames": frame_number,
                "total_frames": processor.total_frames,
                "fps": processor.original_fps,
            })

        active_processors[source_id]["status"] = "completed"
        logger.info(f"Video processing completed: {name} ({source_id})")

    except Exception as e:
        logger.error(f"Video processing error: {e}")
        active_processors[source_id]["status"] = "error"
        active_processors[source_id]["error"] = str(e)
