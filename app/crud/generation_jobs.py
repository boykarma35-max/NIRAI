from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from sqlalchemy import case
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import get_logger
from app.database import GenerationJob, GeneratedVideo
from app.models import JobPriority, JobStatus

logger = get_logger(__name__)


class DatabaseOperationError(RuntimeError):
    pass


def create_job(db: Session, job: GenerationJob) -> GenerationJob:
    try:
        db.add(job)
        db.commit()
        db.refresh(job)
        return job
    except SQLAlchemyError as e:
        db.rollback()
        logger.error(f"Failed to create job: {e}")
        raise DatabaseOperationError("Failed to create job") from e


def get_job(db: Session, job_id: str) -> Optional[GenerationJob]:
    return db.query(GenerationJob).filter(GenerationJob.id == job_id).first()


def update_job(db: Session, job: GenerationJob, **fields: Any) -> GenerationJob:
    try:
        for key, value in fields.items():
            setattr(job, key, value)
        db.commit()
        db.refresh(job)
        return job
    except SQLAlchemyError as e:
        db.rollback()
        logger.error(f"Failed to update job {job.id}: {e}")
        raise DatabaseOperationError("Failed to update job") from e


def create_generated_video(
    db: Session,
    *,
    video_id: str,
    job_id: str,
    file_path: str,
    file_size: Optional[int] = None,
    duration: Optional[float] = None,
) -> GeneratedVideo:
    try:
        video = GeneratedVideo(
            id=video_id,
            job_id=job_id,
            file_path=file_path,
            file_size=file_size,
            duration=duration,
        )
        db.add(video)
        db.commit()
        db.refresh(video)
        return video
    except SQLAlchemyError as e:
        db.rollback()
        logger.error(f"Failed to create generated video record for job {job_id}: {e}")
        raise DatabaseOperationError("Failed to create generated video") from e


def claim_next_pending_job(db: Session) -> Optional[GenerationJob]:
    """Atomically claim the next pending job for processing.

    Uses SELECT ... FOR UPDATE SKIP LOCKED on PostgreSQL to avoid concurrent workers
    selecting the same job.
    """

    priority_rank = case(
        (GenerationJob.priority == JobPriority.CRITICAL, 0),
        (GenerationJob.priority == JobPriority.HIGH, 1),
        (GenerationJob.priority == JobPriority.MEDIUM, 2),
        (GenerationJob.priority == JobPriority.LOW, 3),
        else_=4,
    )

    job = (
        db.query(GenerationJob)
        .filter(GenerationJob.status == JobStatus.PENDING)
        .order_by(priority_rank.asc(), GenerationJob.created_at.asc())
        .with_for_update(skip_locked=True)
        .first()
    )

    if not job:
        return None

    job.status = JobStatus.PROCESSING
    job.started_at = datetime.utcnow()
    job.retry_count += 1

    try:
        db.commit()
        db.refresh(job)
        return job
    except SQLAlchemyError as e:
        db.rollback()
        logger.error(f"Failed to claim job {job.id}: {e}")
        raise DatabaseOperationError("Failed to claim pending job") from e
