import os
import json
import time
from typing import Dict, Any, Optional
from pathlib import Path
import uuid
from datetime import datetime
import requests
import importlib
import hmac
import hashlib

from sqlalchemy.orm import Session
from celery import Celery
from celery.signals import task_prerun, task_postrun, task_failure, task_retry, task_success
from tenacity import retry, stop_after_attempt, wait_exponential

from app.database import get_db, JobStatus, JobPriority, VideoGenerationJob, BatchJob, FileUpload
from app.config import settings, get_logger

logger = get_logger(__name__)

# Celery configuration
if settings.redis_url:
    broker_url = f"{settings.redis_url}/0"
    result_backend = f"{settings.redis_url}/1"
else:
    broker_url = "redis://localhost:6379/0"
    result_backend = "redis://localhost:6379/1"

app = Celery(
    "video_generation",
    broker=broker_url,
    backend=result_backend,
    include=["app.worker"]
)

app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=3600,  # 1 hour per task max
    task_soft_time_limit=3300,  # 55 minutes soft limit
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=100,
    result_expires=3600,
    beat_schedule={
        "cleanup-failed-tasks": {
            "task": "app.worker.cleanup_failed_tasks",
            "schedule": 300.0,  # Run every 5 minutes
        },
        "retry-pending-jobs": {
            "task": "app.worker.retry_pending_jobs",
            "schedule": 60.0,  # Run every minute
        },
    }
)

class JobTimeoutError(Exception):
    """Custom exception for job timeouts."""
    pass

def get_pending_job(db: Session) -> Optional[VideoGenerationJob]:
    """Get next pending job based on priority."""
    # Simple priority ordering - critical first, then high, medium, low
    priority_order = {
        JobPriority.CRITICAL: 0,
        JobPriority.HIGH: 1,
        JobPriority.MEDIUM: 2,
        JobPriority.LOW: 3
    }
    
    # Query all pending jobs
    pending_jobs = db.query(VideoGenerationJob).filter(
        VideoGenerationJob.status == JobStatus.PENDING
    ).order_by(
        VideoGenerationJob.created_at.asc()
    ).all()
    
    # Sort by priority
    pending_jobs.sort(key=lambda j: priority_order.get(j.priority, 2))
    
    return pending_jobs[0] if pending_jobs else None

@app.task(bind=True)
def process_video_generation(self):
    """Main task to process video generation jobs from the queue."""
    db = next(get_db())
    
    try:
        # Get next pending job
        job = get_pending_job(db)
        
        if not job:
            logger.debug("No pending jobs found")
            return None
        
        # Mark job as processing
        job.status = JobStatus.PROCESSING
        job.started_at = datetime.utcnow()
        job.retry_count += 1
        db.commit()
        
        logger.info(f"Processing job {job.id} of type {job.job_type}")
        
        # Process based on job type
        job_type_map = {
            "image_to_video": process_image_to_video,
            "text_to_video": process_text_to_video,
            "image_generation": process_image_generation,
        }
        
        task_func = job_type_map.get(job.job_type)
        if not task_func:
            raise ValueError(f"Unknown job type: {job.job_type}")
        
        # Execute the specific task
        result = task_func.delay(job.id)
        
        return {"job_id": job.id, "result": result.id}
        
    except Exception as e:
        logger.error(f"Error in process_video_generation: {e}", exc_info=True)
        if 'job' in locals() and job:
            job.status = JobStatus.FAILED
            job.error_message = str(e)
            db.commit()
            trigger_webhook.delay(job.id)
        raise
    finally:
        db.close()

@app.task(bind=True, max_retries=3)
@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=4, max=30),
    reraise=True
)
def process_image_to_video(self, job_id: str):
    """Process image to video conversion."""
    logger.info(f"Starting image to video conversion for job {job_id}")
    db = next(get_db())
    
    try:
        job = db.query(VideoGenerationJob).filter(VideoGenerationJob.id == job_id).first()
        if not job:
            raise ValueError(f"Job {job_id} not found")
        
        # Update progress
        job.progress = 10
        job.message = "Loading image file..."
        db.commit()
        
        # Extract file path
        from app.storage import FileStore
        file_store = FileStore(Path(settings.uploads_dir), settings.allowed_extensions)
        file_path = file_store.get_file_path(job.file_id)
        
        if not file_path or not file_path.exists():
            raise FileNotFoundError(f"Input file not found: {job.file_id}")
        
        # Simulate video generation (replace with actual implementation)
        job.progress = 30
        job.message = "Converting image to video..."
        db.commit()
        
        # Simulate processing time
        time.sleep(5)
        
        # Generate output video
        video_id = str(uuid.uuid4())
        output_file = Path(settings.videos_dir) / f"{video_id}.mp4"
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Simulate video file creation
        with open(output_file, "wb") as f:
            f.write(b"Simulated video content")
        
        # Update job status
        job.progress = 100
        job.status = JobStatus.COMPLETED
        job.result_id = video_id
        job.message = "Video generation completed successfully"
        job.completed_at = datetime.utcnow()
        db.commit()
        
        # Trigger webhook
        trigger_webhook.delay(job_id)
        
        return {
            "video_id": video_id,
            "file_path": str(output_file),
            "duration": job.duration,
            "fps": job.fps
        }
        
    except Exception as e:
        logger.error(f"Error in process_image_to_video for job {job_id}: {e}", exc_info=True)
        
        job.status = JobStatus.FAILED
        job.error_message = str(e)
        job.completed_at = datetime.utcnow()
        db.commit()
        
        trigger_webhook.delay(job_id)
        
        # Retry logic
        if job.retry_count < job.max_retries:
            job.retry_count += 1
            job.status = JobStatus.PENDING
            db.commit()
            raise self.retry(countdown=2 ** self.retry_count)
        
        return {"error": str(e)}
    finally:
        db.close()

@app.task(bind=True, max_retries=3)
@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=4, max=30),
    reraise=True
)
def process_text_to_video(self, job_id: str):
    """Process text to video generation."""
    logger.info(f"Starting text to video generation for job {job_id}")
    db = next(get_db())
    
    try:
        job = db.query(VideoGenerationJob).filter(VideoGenerationJob.id == job_id).first()
        if not job:
            raise ValueError(f"Job {job_id} not found")
        
        # Update progress
        job.progress = 20
        job.message = "Generating video from text prompt..."
        db.commit()
        
        # Simulate AI video generation
        time.sleep(8)  # Simulate processing time
        
        # Generate output video
        video_id = str(uuid.uuid4())
        output_file = Path(settings.videos_dir) / f"{video_id}.mp4"
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Simulate video file creation
        with open(output_file, "wb") as f:
            f.write(b"Simulated AI generated video content")
        
        # Update job status
        job.progress = 100
        job.status = JobStatus.COMPLETED
        job.result_id = video_id
        job.message = "AI video generation completed successfully"
        job.completed_at = datetime.utcnow()
        db.commit()
        
        trigger_webhook.delay(job_id)
        
        return {
            "video_id": video_id,
            "file_path": str(output_file),
            "prompt": job.prompt
        }
        
    except Exception as e:
        logger.error(f"Error in process_text_to_video for job {job_id}: {e}", exc_info=True)
        
        job.status = JobStatus.FAILED
        job.error_message = str(e)
        job.completed_at = datetime.utcnow()
        db.commit()
        
        trigger_webhook.delay(job_id)
        
        if job.retry_count < job.max_retries:
            job.retry_count += 1
            job.status = JobStatus.PENDING
            db.commit()
            raise self.retry(countdown=2 ** self.retry_count)
        
        return {"error": str(e)}
    finally:
        db.close()

@app.task(bind=True, max_retries=3)
@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=4, max=30),
    reraise=True
)
def process_image_generation(self, job_id: str):
    """Process image generation."""
    logger.info(f"Starting image generation for job {job_id}")
    db = next(get_db())
    
    try:
        job = db.query(VideoGenerationJob).filter(VideoGenerationJob.id == job_id).first()
        if not job:
            raise ValueError(f"Job {job_id} not found")
        
        # Update progress
        job.progress = 25
        job.message = "Generating image from text..."
        db.commit()
        
        # Simulate AI image generation
        time.sleep(3)  # Simulate processing time
        
        # Generate output image
        image_id = str(uuid.uuid4())
        output_file = Path(settings.videos_dir) / f"{image_id}.png"
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Simulate image file creation
        with open(output_file, "wb") as f:
            f.write(b"Simulated AI generated image content")
        
        # Update job status
        job.progress = 100
        job.status = JobStatus.COMPLETED
        job.result_id = image_id
        job.message = "AI image generation completed successfully"
        job.completed_at = datetime.utcnow()
        db.commit()
        
        trigger_webhook.delay(job_id)
        
        return {
            "image_id": image_id,
            "file_path": str(output_file),
            "prompt": job.prompt
        }
        
    except Exception as e:
        logger.error(f"Error in process_image_generation for job {job_id}: {e}", exc_info=True)
        
        job.status = JobStatus.FAILED
        job.error_message = str(e)
        job.completed_at = datetime.utcnow()
        db.commit()
        
        trigger_webhook.delay(job_id)
        
        if job.retry_count < job.max_retries:
            job.retry_count += 1
            job.status = JobStatus.PENDING
            db.commit()
            raise self.retry(countdown=2 ** self.retry_count)
        
        return {"error": str(e)}
    finally:
        db.close()

@app.task
def trigger_webhook(job_id: str):
    """Trigger webhook notification for job status update."""
    db = next(get_db())
    
    try:
        job = db.query(VideoGenerationJob).filter(VideoGenerationJob.id == job_id).first()
        if not job or not job.webhook_url:
            return
        
        payload = {
            "job_id": job_id,
            "status": job.status.value,
            "progress": job.progress,
            "message": job.message,
            "result_id": job.result_id,
            "created_at": job.created_at.isoformat() if job.created_at else None,
            "updated_at": job.updated_at.isoformat() if job.updated_at else None,
            "webhook_secret": job.webhook_secret
        }
        
        headers = {
            "Content-Type": "application/json",
            "X-Job-ID": job_id
        }
        
        if job.webhook_secret:
            payload_str = json.dumps(payload, sort_keys=True)
            signature = hmac.new(
                job.webhook_secret.encode(),
                payload_str.encode(),
                hashlib.sha256
            ).hexdigest()
            headers["X-Webhook-Signature"] = f"sha256={signature}"
        
        response = requests.post(
            job.webhook_url,
            json=payload,
            headers=headers,
            timeout=30
        )
        
        logger.info(f"Webhook triggered for job {job_id}: {response.status_code}")
        
    except Exception as e:
        logger.error(f"Failed to trigger webhook for job {job_id}: {e}")
    finally:
        db.close()

@app.task
def cleanup_failed_tasks():
    """Clean up old failed tasks and temporary files."""
    db = next(get_db())
    
    try:
        cutoff_date = datetime.utcnow()
        cutoff_date = cutoff_date.replace(hour=cutoff_date.hour - 24)
        
        # Find old failed jobs
        old_failed_jobs = db.query(VideoGenerationJob).filter(
            VideoGenerationJob.status == JobStatus.FAILED,
            VideoGenerationJob.completed_at < cutoff_date
        ).all()
        
        for job in old_failed_jobs:
            logger.info(f"Cleaning up old failed job {job.id}")
            # Clean up associated files
            if job.result_id:
                file_path = Path(settings.videos_dir) / f"{job.result_id}.*"
                for fp in file_path.parent.glob(file_path.name):
                    try:
                        fp.unlink()
                        logger.info(f"Cleaned up file {fp}")
                    except Exception as e:
                        logger.warning(f"Failed to clean up file {fp}: {e}")
            
            # Delete job from database
            db.delete(job)
        
        db.commit()
        logger.info(f"Cleaned up {len(old_failed_jobs)} old failed jobs")
        
    except Exception as e:
        logger.error(f"Error in cleanup_failed_tasks: {e}")
        db.rollback()
    finally:
        db.close()

@app.task
def retry_pending_jobs():
    """Retry jobs that are stuck in pending state."""
    db = next(get_db())
    
    try:
        cutoff_date = datetime.utcnow()
        cutoff_date = cutoff_date.replace(hour=cutoff_date.hour - 2)
        
        # Find stuck pending jobs
        stuck_jobs = db.query(VideoGenerationJob).filter(
            VideoGenerationJob.status == JobStatus.PENDING,
            VideoGenerationJob.created_at < cutoff_date,
            VideoGenerationJob.retry_count < VideoGenerationJob.max_retries
        ).all()
        
        for job in stuck_jobs:
            logger.info(f"Retrying stuck job {job.id}")
            job.retry_count += 1
            process_video_generation.delay()
        
        db.commit()
        logger.info(f"Scheduled retry for {len(stuck_jobs)} stuck jobs")
        
    except Exception as e:
        logger.error(f"Error in retry_pending_jobs: {e}")
        db.rollback()
    finally:
        db.close()

# Celery signals for monitoring
@task_prerun.connect
def task_prerun_handler(task_id, task, args, kwargs, **extras):
    logger.debug(f"Task {task.name} started: {task_id}")

@task_postrun.connect
def task_postrun_handler(task_id, task, args, kwargs, retval, state, **extras):
    logger.debug(f"Task {task.name} completed: {task_id}")

@task_failure.connect
def task_failure_handler(task_id, exception, args, kwargs, traceback, einfo, **extras):
    logger.error(f"Task {task_id} failed: {exception}")

@task_retry.connect
def task_retry_handler(request, reason, einfo, **extras):
    logger.warning(f"Task {request.id} retrying: {reason}")

@task_success.connect
def task_success_handler(result, **kwargs):
    logger.info(f"Task succeeded: {kwargs.get('sender')}")