"""Application configuration management via environment variables."""

import os
from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment or .env file."""

    # Application
    APP_NAME: str = "Traffic Incident Detection System"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./data/traffic_incidents.db"

    # YOLO Model
    YOLO_MODEL: str = "yolov8n.pt"
    CONFIDENCE_THRESHOLD: float = 0.4
    IOU_THRESHOLD: float = 0.5

    # Detection classes (COCO): 0=person, 1=bicycle, 2=car, 3=motorcycle, 5=bus, 7=truck
    DETECTION_CLASSES: list[int] = [0, 1, 2, 3, 5, 7]

    # Video Processing
    PROCESSING_FPS: int = 10
    MAX_STREAMS: int = 4
    FRAME_WIDTH: int = 640
    FRAME_HEIGHT: int = 480

    # Accident Detection Thresholds
    COLLISION_IOU_THRESHOLD: float = 0.3
    SUDDEN_STOP_SPEED_THRESHOLD: float = 5.0
    SPEED_DROP_RATIO: float = 0.3
    ABNORMAL_ANGLE_THRESHOLD: float = 45.0
    STATIONARY_FRAMES_THRESHOLD: int = 30

    # File Storage
    BASE_DIR: Path = Path(__file__).parent
    UPLOAD_DIR: Path = BASE_DIR / "data" / "uploads"
    CLIPS_DIR: Path = BASE_DIR / "data" / "clips"
    REPORTS_DIR: Path = BASE_DIR / "data" / "reports"
    MODELS_DIR: Path = BASE_DIR / "data" / "models"

    # Alerts
    ALERT_WEBHOOK_URL: str = ""
    ALERT_COOLDOWN_SECONDS: int = 30

    # CORS
    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()

# Ensure directories exist
for d in [settings.UPLOAD_DIR, settings.CLIPS_DIR, settings.REPORTS_DIR, settings.MODELS_DIR]:
    d.mkdir(parents=True, exist_ok=True)
