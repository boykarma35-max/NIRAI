from sqlalchemy import create_engine, Column, String, Integer, Float, Text, DateTime, Boolean, JSON, ForeignKey, Enum as SQLEnum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from sqlalchemy.sql import func, case
from typing import Optional
from pathlib import Path
import enum
from app.config import settings

Base = declarative_base()

class JobPriority(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class JobStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    TIMEOUT = "timeout"

class JobType(str, enum.Enum):
    IMAGE_TO_VIDEO = "image_to_video"
    TEXT_TO_VIDEO = "text_to_video"
    IMAGE_GENERATION = "image_generation"
    BATCH_JOB = "batch_job"

class VideoGenerationJob(Base):
    """Database model for individual video generation jobs."""
    __tablename__ = "video_generation_jobs"
    
    id = Column(String(36), primary_key=True)
    job_type = Column(SQLEnum(JobType), nullable=False)
    status = Column(SQLEnum(JobStatus), default=JobStatus.PENDING, nullable=False)
    priority = Column(SQLEnum(JobPriority), default=JobPriority.MEDIUM, nullable=False)
    
    retry_count = Column(Integer, default=0)
    max_retries = Column(Integer, default=3)
    
    # Job parameters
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
    
    # Batch relationship
    batch_id = Column(String(36), ForeignKey("batch_jobs.id"), nullable=True)
    batch = relationship("BatchJob", back_populates="jobs")
    
    # Timestamps
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    
    # Error handling
    error_message = Column(Text, nullable=True)
    error_details = Column(JSON, nullable=True)

class BatchJob(Base):
    """Database model for batch jobs."""
    __tablename__ = "batch_jobs"
    
    id = Column(String(36), primary_key=True)
    status = Column(SQLEnum(JobStatus), default=JobStatus.PENDING, nullable=False)
    priority = Column(SQLEnum(JobPriority), default=JobPriority.MEDIUM, nullable=False)
    
    # Batch metadata
    job_count = Column(Integer, default=0)
    completed_count = Column(Integer, default=0)
    failed_count = Column(Integer, default=0)
    progress = Column(Integer, default=0)
    message = Column(Text, nullable=True)
    webhook_url = Column(String(500), nullable=True)
    
    # Relationships
    jobs = relationship("VideoGenerationJob", back_populates="batch", cascade="all, delete-orphan")
    
    # Timestamps
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)

class FileUpload(Base):
    """Database model for uploaded files."""
    __tablename__ = "file_uploads"
    
    id = Column(String(36), primary_key=True)
    original_filename = Column(String(500), nullable=False)
    file_path = Column(String(1000), nullable=False)
    file_size = Column(Integer, nullable=False)
    mime_type = Column(String(100), nullable=True)
    
    created_at = Column(DateTime, default=func.now())
    uploaded_by = Column(String(100), nullable=True)

# Database configuration
DATABASE_URL = settings.database_url

if DATABASE_URL.startswith("sqlite"):
    # SQLite configuration
    engine = create_engine(
        DATABASE_URL,
        connect_args={"check_same_thread": False}
    )
else:
    # PostgreSQL configuration
    engine = create_engine(DATABASE_URL)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    """Get database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def create_tables():
    """Create all database tables."""
    Base.metadata.create_all(bind=engine)

def drop_tables():
    """Drop all database tables."""
    Base.metadata.drop_all(bind=engine)