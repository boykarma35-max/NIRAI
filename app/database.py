from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime
from typing import Any, Iterator

from sqlalchemy import (
    JSON,
    CheckConstraint,
    Column,
    DateTime,
    Enum as SQLEnum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    create_engine,
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker, Session
from sqlalchemy.sql import func

from app.config import settings, get_logger
from app.models import JobPriority, JobStatus, JobType

logger = get_logger(__name__)

Base = declarative_base()

SYSTEM_USER_ID = "00000000-0000-0000-0000-000000000000"
SYSTEM_USERNAME = "system"
SYSTEM_EMAIL = "system@localhost"

# Reuse enum types across models to avoid duplicate type creation (PostgreSQL)
job_type_enum = SQLEnum(JobType, name="job_type")
job_status_enum = SQLEnum(JobStatus, name="job_status")
job_priority_enum = SQLEnum(JobPriority, name="job_priority")


class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True)
    username = Column(String(150), nullable=False, unique=True, index=True)
    email = Column(String(320), nullable=False, unique=True, index=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    jobs = relationship("GenerationJob", back_populates="user")


class GenerationJob(Base):
    """Database model for video/image generation jobs."""

    __tablename__ = "generation_jobs"
    __table_args__ = (
        Index("ix_generation_jobs_user_id", "user_id"),
        Index("ix_generation_jobs_status", "status"),
    )

    id = Column(String(36), primary_key=True)

    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    user = relationship("User", back_populates="jobs")

    job_type = Column(job_type_enum, nullable=False)
    status = Column(job_status_enum, default=JobStatus.PENDING, nullable=False)

    input_data = Column(JSON, nullable=True)
    output_path = Column(String(1000), nullable=True)

    # Existing queue/runtime metadata (kept for backwards compatibility with current API)
    priority = Column(job_priority_enum, default=JobPriority.MEDIUM, nullable=False)
    retry_count = Column(Integer, default=0)
    max_retries = Column(Integer, default=3)

    # Job parameters (duplicated in input_data for easier querying/debugging)
    prompt = Column(Text, nullable=True)
    file_id = Column(String(36), nullable=True)
    motion_intensity = Column(Float, nullable=True)
    duration = Column(Integer, default=5)
    fps = Column(Integer, default=24)
    style = Column(String(100), nullable=True)

    # Job metadata
    progress = Column(Integer, default=0)
    message = Column(Text, nullable=True)
    result_id = Column(String(36), nullable=True)
    webhook_url = Column(String(500), nullable=True)
    webhook_secret = Column(String(100), nullable=True)

    # Batch relationship (optional)
    batch_id = Column(String(36), ForeignKey("batch_jobs.id"), nullable=True)
    batch = relationship("BatchJob", back_populates="jobs")

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    error_message = Column(Text, nullable=True)
    error_details = Column(JSON, nullable=True)

    videos = relationship("GeneratedVideo", back_populates="job", cascade="all, delete-orphan")


class GeneratedVideo(Base):
    __tablename__ = "generated_videos"
    __table_args__ = (Index("ix_generated_videos_job_id", "job_id"),)

    id = Column(String(36), primary_key=True)
    job_id = Column(String(36), ForeignKey("generation_jobs.id", ondelete="CASCADE"), nullable=False)

    file_path = Column(String(1000), nullable=False)
    file_size = Column(Integer, nullable=True)
    duration = Column(Float, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    job = relationship("GenerationJob", back_populates="videos")


class ModelConfig(Base):
    __tablename__ = "model_configs"
    __table_args__ = (
        CheckConstraint(
            "temperature >= 0.0 AND temperature <= 2.0",
            name="ck_model_configs_temperature_range",
        ),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    model_name = Column(String(200), nullable=False, unique=True, index=True)
    temperature = Column(Float, nullable=False)
    parameters = Column(JSON, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class BatchJob(Base):
    """Database model for batch jobs."""

    __tablename__ = "batch_jobs"

    id = Column(String(36), primary_key=True)
    status = Column(job_status_enum, default=JobStatus.PENDING, nullable=False)
    priority = Column(job_priority_enum, default=JobPriority.MEDIUM, nullable=False)

    job_count = Column(Integer, default=0)
    completed_count = Column(Integer, default=0)
    failed_count = Column(Integer, default=0)
    progress = Column(Integer, default=0)
    message = Column(Text, nullable=True)
    webhook_url = Column(String(500), nullable=True)

    jobs = relationship("GenerationJob", back_populates="batch", cascade="all, delete-orphan")

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)


class FileUpload(Base):
    """Database model for uploaded files."""

    __tablename__ = "file_uploads"

    id = Column(String(36), primary_key=True)
    original_filename = Column(String(500), nullable=False)
    file_path = Column(String(1000), nullable=False)
    file_size = Column(Integer, nullable=False)
    mime_type = Column(String(100), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    uploaded_by = Column(String(100), nullable=True)


DATABASE_URL = settings.database_url

_engine_kwargs: dict[str, Any] = {
    "pool_pre_ping": True,
    "echo": settings.debug,
}

if DATABASE_URL.startswith("sqlite"):
    _engine_kwargs.update(
        {
            "connect_args": {"check_same_thread": False},
        }
    )
else:
    _engine_kwargs.update(
        {
            "pool_size": settings.db_pool_size,
            "max_overflow": settings.db_max_overflow,
            "pool_timeout": settings.db_pool_timeout,
            "pool_recycle": settings.db_pool_recycle,
        }
    )

engine = create_engine(DATABASE_URL, **_engine_kwargs)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, expire_on_commit=False, bind=engine)


def get_db() -> Iterator[Session]:
    """FastAPI dependency that provides a database session per request."""

    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


@contextmanager
def session_scope() -> Iterator[Session]:
    """Context manager for DB usage outside FastAPI dependency injection (e.g. Celery)."""

    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def create_tables() -> None:
    Base.metadata.create_all(bind=engine)


def drop_tables() -> None:
    Base.metadata.drop_all(bind=engine)


def seed_initial_data(db: Session) -> None:
    """Create a default system user and a default model config if missing."""

    system_user = db.query(User).filter(User.id == SYSTEM_USER_ID).first()
    if not system_user:
        db.add(
            User(
                id=SYSTEM_USER_ID,
                username=SYSTEM_USERNAME,
                email=SYSTEM_EMAIL,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
            )
        )

    default_model = db.query(ModelConfig).filter(ModelConfig.model_name == "default").first()
    if not default_model:
        db.add(
            ModelConfig(
                model_name="default",
                temperature=0.8,
                parameters={"preset": "creative"},
            )
        )

    db.commit()


def init_db() -> None:
    """Initialize schema (dev-only) and ensure minimal seed data exists."""

    create_tables()
    with session_scope() as db:
        try:
            seed_initial_data(db)
        except Exception as e:
            logger.warning(f"Failed to seed initial data: {e}")
            db.rollback()
