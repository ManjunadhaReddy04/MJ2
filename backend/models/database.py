"""Database setup and session management using SQLAlchemy.

Uses synchronous SQLite engine wrapped for async FastAPI compatibility,
avoiding greenlet dependency issues on Python 3.14.
"""

import asyncio
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from config import settings

# Convert async URL to sync URL for SQLite
db_url = settings.DATABASE_URL.replace("sqlite+aiosqlite", "sqlite")
db_path = Path(db_url.replace("sqlite:///", ""))
db_path.parent.mkdir(parents=True, exist_ok=True)

engine = create_engine(
    db_url,
    echo=False,
    connect_args={"check_same_thread": False},
)

SessionLocal = sessionmaker(
    bind=engine,
    class_=Session,
    expire_on_commit=False,
)

# Alias for backward compat with incident_service.py
async_session_factory = SessionLocal


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""
    pass


async def get_db():
    """Dependency that provides a database session."""
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def get_db_sync():
    """Synchronous version of get_db for non-async contexts."""
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


async def init_db():
    """Create all tables on startup."""
    from models.orm import Incident, Alert, VideoSource  # noqa: F401
    Base.metadata.create_all(bind=engine)


async def close_db():
    """Dispose engine on shutdown."""
    engine.dispose()
