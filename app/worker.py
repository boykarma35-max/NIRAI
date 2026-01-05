import json
import time
from typing import Optional
from pathlib import Path
import uuid
from datetime import datetime, timedelta
import requests
import hmac
import hashlib
import logging

from celery import Celery
from celery.signals import task_prerun, task_postrun, task_failure, task_retry, task_success
from tenacity import retry, stop_after_attempt, wait_exponential

from app.database import session_scope, JobStatus, GenerationJob, GeneratedVideo, ModelConfig
from app.crud import claim_next_pending_job
from app.models import JobType
from app.config import settings, get_logger
from app.ai_models.integration import get_job_processor, ContentGenerator, create_progress_callback
from app.ai_models.base import ProgressUpdate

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
        "initialize-ai-models": {
            "task": "app.worker.initialize_ai_models",
            "schedule": 300.0,  # Run every 5 minutes to keep models healthy
        },
    }
)

# Global job processor
_job_processor: Optional[ContentGenerator] = None


class JobTimeoutError(Exception):
    """Custom exception for job timeouts."""
    pass


def get_job_processor() -> ContentGenerator:
    """Get or create the global job processor."""
    global _job_processor
    if _job_processor is None:
        _job_processor = ContentGenerator()
    return _job_processor


@app.task(bind=True)
def initialize_ai_models(self):
    """Initialize AI models on worker startup."""
    try:
        logger.info("Initializing AI models...")
        processor = get_job_processor()
        result = asyncio.run(processor.initialize())
        logger.info(f"AI models initialized: {result}")
        return {"success": result, "models": list(processor.get_model_status().keys())}
    except Exception as e:
        logger.error(f"Failed to initialize AI models: {e}", exc_info=True)
        return {"success": False, "error": str(e)}


@app.task(bind=True)
def process_video_generation(self):
    """Main task to process generation jobs from the queue."""

    with session_scope() as db:
        job: Optional[GenerationJob] = None

        try:
            job = claim_next_pending_job(db)
            if not job:
                logger.debug("No pending jobs found")
                return None

            logger.info(f"Processing job {job.id} of type {job.job_type}")

            # Update status to processing
            job.status = JobStatus.PROCESSING
            job.started_at = datetime.utcnow()
            db.commit()

            # Initialize AI models if not already done
            processor = get_job_processor()
            if processor._factory is None:
                asyncio.run(processor.initialize())

            # Create progress callback
            progress_cb = create_progress_callback(job.id, db)

            # Route to appropriate processing function
            job_type_map = {
                JobType.IMAGE_TO_VIDEO: process_image_to_video_ai,
                JobType.TEXT_TO_VIDEO: process_text_to_video_ai,
                JobType.IMAGE_GENERATION: process_image_generation_ai,
            }

            task_func = job_type_map.get(job.job_type)
            if not task_func:
                raise ValueError(f"Unknown job type: {job.job_type}")

            result = task_func(job.id)
            return result

        except Exception as e:
            logger.error(f"Error in process_video_generation: {e}", exc_info=True)
            if job:
                job.status = JobStatus.FAILED
                job.error_message = str(e)
                job.completed_at = datetime.utcnow()
                db.commit()
                trigger_webhook.delay(job.id)
            raise


@app.task(bind=True, max_retries=3)
@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=4, max=30),
    reraise=True,
)
def process_image_to_video_ai(self, job_id: str):
    """Process image to video conversion using AI models."""

    logger.info(f"Starting AI image to video conversion for job {job_id}")

    with session_scope() as db:
        job: Optional[GenerationJob] = db.query(GenerationJob).filter(GenerationJob.id == job_id).first()
        if not job:
            raise ValueError(f"Job {job_id} not found")

        try:
            job.progress = 10
            job.message = "Loading image file..."
            db.commit()

            from app.storage import FileStore

            file_store = FileStore(Path(settings.uploads_dir), settings.allowed_extensions)
            file_path = file_store.get_file_path(job.file_id)

            if not file_path or not file_path.exists():
                raise FileNotFoundError(f"Input file not found: {job.file_id}")

            job.progress = 30
            job.message = "Converting image to video with AI..."
            db.commit()

            # Get the job processor
            processor = get_job_processor()
            progress_cb = create_progress_callback(job_id, db)

            # Generate video using AI
            result = asyncio.run(processor.generate_image_to_video(
                job_id=job.id,
                image_path=str(file_path),
                motion_intensity=job.motion_intensity or 0.5,
                duration=job.duration or 5,
                fps=job.fps or 24,
                prompt=job.prompt,
                webhook_url=job.webhook_url,
                webhook_secret=job.webhook_secret,
                progress_callback=progress_cb,
            ))

            if not result.success:
                raise Exception(result.error_message or "AI generation failed")

            # Save generated video
            video_id = result.result_id or str(uuid.uuid4())
            output_file = Path(result.output_path) if result.output_path else Path(settings.videos_dir) / f"{video_id}.mp4"
            
            if not output_file.exists() and result.output_url:
                # Download from URL
                output_file.parent.mkdir(parents=True, exist_ok=True)
                response = requests.get(result.output_url)
                with open(output_file, "wb") as f:
                    f.write(response.content)

            file_size = output_file.stat().st_size if output_file.exists() else None

            job.progress = 100
            job.status = JobStatus.COMPLETED
            job.result_id = video_id
            job.output_path = str(output_file)
            job.message = f"AI video generation completed successfully using {result.model_used}"
            job.completed_at = datetime.utcnow()

            db.add(
                GeneratedVideo(
                    id=video_id,
                    job_id=job.id,
                    file_path=str(output_file),
                    file_size=file_size,
                    duration=float(job.duration) if job.duration is not None else None,
                )
            )
            db.commit()

            trigger_webhook.delay(job_id)

            return {
                "video_id": video_id,
                "file_path": str(output_file),
                "duration": job.duration,
                "fps": job.fps,
                "model_used": result.model_used,
            }

        except Exception as e:
            logger.error(f"Error in process_image_to_video_ai for job {job_id}: {e}", exc_info=True)

            job.status = JobStatus.FAILED
            job.error_message = str(e)
            job.completed_at = datetime.utcnow()
            db.commit()

            trigger_webhook.delay(job_id)

            if job.retry_count < job.max_retries:
                job.status = JobStatus.PENDING
                db.commit()
                raise self.retry(countdown=2 ** max(job.retry_count, 1))

            return {"error": str(e)}


@app.task(bind=True, max_retries=3)
@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=4, max=30),
    reraise=True,
)
def process_text_to_video_ai(self, job_id: str):
    """Process text to video generation using AI models."""

    logger.info(f"Starting AI text to video generation for job {job_id}")

    with session_scope() as db:
        job: Optional[GenerationJob] = db.query(GenerationJob).filter(GenerationJob.id == job_id).first()
        if not job:
            raise ValueError(f"Job {job_id} not found")

        try:
            job.progress = 20
            job.message = "Generating video from text prompt..."
            db.commit()

            # Get the job processor
            processor = get_job_processor()
            progress_cb = create_progress_callback(job_id, db)

            # Generate video using AI
            result = asyncio.run(processor.generate_text_to_video(
                job_id=job.id,
                prompt=job.prompt or "",
                duration=job.duration or 5,
                fps=job.fps or 24,
                style=job.style,
                webhook_url=job.webhook_url,
                webhook_secret=job.webhook_secret,
                progress_callback=progress_cb,
            ))

            if not result.success:
                raise Exception(result.error_message or "AI generation failed")

            # Save generated video
            video_id = result.result_id or str(uuid.uuid4())
            output_file = Path(result.output_path) if result.output_path else Path(settings.videos_dir) / f"{video_id}.mp4"
            
            if not output_file.exists() and result.output_url:
                # Download from URL
                output_file.parent.mkdir(parents=True, exist_ok=True)
                response = requests.get(result.output_url)
                with open(output_file, "wb") as f:
                    f.write(response.content)

            file_size = output_file.stat().st_size if output_file.exists() else None

            job.progress = 100
            job.status = JobStatus.COMPLETED
            job.result_id = video_id
            job.output_path = str(output_file)
            job.message = f"AI video generation completed successfully using {result.model_used}"
            job.completed_at = datetime.utcnow()

            db.add(
                GeneratedVideo(
                    id=video_id,
                    job_id=job.id,
                    file_path=str(output_file),
                    file_size=file_size,
                    duration=float(job.duration) if job.duration is not None else None,
                )
            )
            db.commit()

            trigger_webhook.delay(job_id)

            return {
                "video_id": video_id,
                "file_path": str(output_file),
                "prompt": job.prompt,
                "model_used": result.model_used,
            }

        except Exception as e:
            logger.error(f"Error in process_text_to_video_ai for job {job_id}: {e}", exc_info=True)

            job.status = JobStatus.FAILED
            job.error_message = str(e)
            job.completed_at = datetime.utcnow()
            db.commit()

            trigger_webhook.delay(job_id)

            if job.retry_count < job.max_retries:
                job.status = JobStatus.PENDING
                db.commit()
                raise self.retry(countdown=2 ** max(job.retry_count, 1))

            return {"error": str(e)}


@app.task(bind=True, max_retries=3)
@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=4, max=30),
    reraise=True,
)
def process_image_generation_ai(self, job_id: str):
    """Process image generation using AI models."""

    logger.info(f"Starting AI image generation for job {job_id}")

    with session_scope() as db:
        job: Optional[GenerationJob] = db.query(GenerationJob).filter(GenerationJob.id == job_id).first()
        if not job:
            raise ValueError(f"Job {job_id} not found")

        try:
            job.progress = 25
            job.message = "Generating image from text..."
            db.commit()

            # Get the job processor
            processor = get_job_processor()
            progress_cb = create_progress_callback(job_id, db)

            # Generate image using AI
            result = asyncio.run(processor.generate_image(
                job_id=job.id,
                prompt=job.prompt or "",
                style=job.style,
                webhook_url=job.webhook_url,
                webhook_secret=job.webhook_secret,
                progress_callback=progress_cb,
            ))

            if not result.success:
                raise Exception(result.error_message or "AI generation failed")

            # Save generated image
            image_id = result.result_id or str(uuid.uuid4())
            output_file = Path(result.output_path) if result.output_path else Path(settings.videos_dir) / f"{image_id}.png"
            
            if not output_file.exists() and result.output_url:
                # Download from URL
                output_file.parent.mkdir(parents=True, exist_ok=True)
                response = requests.get(result.output_url)
                with open(output_file, "wb") as f:
                    f.write(response.content)

            file_size = output_file.stat().st_size if output_file.exists() else None

            job.progress = 100
            job.status = JobStatus.COMPLETED
            job.result_id = image_id
            job.output_path = str(output_file)
            job.message = f"AI image generation completed successfully using {result.model_used}"
            job.completed_at = datetime.utcnow()

            db.add(
                GeneratedVideo(
                    id=image_id,
                    job_id=job.id,
                    file_path=str(output_file),
                    file_size=file_size,
                    duration=None,
                )
            )
            db.commit()

            trigger_webhook.delay(job_id)

            return {
                "image_id": image_id,
                "file_path": str(output_file),
                "prompt": job.prompt,
                "model_used": result.model_used,
            }

        except Exception as e:
            logger.error(f"Error in process_image_generation_ai for job {job_id}: {e}", exc_info=True)

            job.status = JobStatus.FAILED
            job.error_message = str(e)
            job.completed_at = datetime.utcnow()
            db.commit()

            trigger_webhook.delay(job_id)

            if job.retry_count < job.max_retries:
                job.status = JobStatus.PENDING
                db.commit()
                raise self.retry(countdown=2 ** max(job.retry_count, 1))

            return {"error": str(e)}


@app.task(bind=True, max_retries=3)
@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=4, max=30),
    reraise=True,
)
def process_image_to_video(self, job_id: str):
    """Process image to video conversion.
    
    This is the legacy method that now delegates to the AI-powered version.
    """
    return process_image_to_video_ai(job_id)


@app.task(bind=True, max_retries=3)
@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=4, max=30),
    reraise=True,
)
def process_text_to_video(self, job_id: str):
    """Process text to video generation.
    
    This is the legacy method that now delegates to the AI-powered version.
    """
    return process_text_to_video_ai(job_id)


@app.task(bind=True, max_retries=3)
@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=4, max=30),
    reraise=True,
)
def process_image_generation(self, job_id: str):
    """Process image generation.
    
    This is the legacy method that now delegates to the AI-powered version.
    """
    return process_image_generation_ai(job_id)


@app.task
def trigger_webhook(job_id: str):
    """Trigger webhook notification for job status update."""

    with session_scope() as db:
        try:
            job = db.query(GenerationJob).filter(GenerationJob.id == job_id).first()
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
                "webhook_secret": job.webhook_secret,
            }

            headers = {
                "Content-Type": "application/json",
                "X-Job-ID": job_id,
            }

            if job.webhook_secret:
                payload_str = json.dumps(payload, sort_keys=True)
                signature = hmac.new(
                    job.webhook_secret.encode(),
                    payload_str.encode(),
                    hashlib.sha256,
                ).hexdigest()
                headers["X-Webhook-Signature"] = f"sha256={signature}"

            response = requests.post(
                job.webhook_url,
                json=payload,
                headers=headers,
                timeout=30,
            )

            logger.info(f"Webhook triggered for job {job_id}: {response.status_code}")

        except Exception as e:
            logger.error(f"Failed to trigger webhook for job {job_id}: {e}")


@app.task
def trigger_webhook_v2(job_id: str, status: str, progress: int, message: str, result_id: Optional[str] = None):
    """Trigger webhook notification with specified status.
    
    This is a simplified version for direct calls.
    """
    with session_scope() as db:
        try:
            job = db.query(GenerationJob).filter(GenerationJob.id == job_id).first()
            if not job or not job.webhook_url:
                return

            payload = {
                "job_id": job_id,
                "status": status,
                "progress": progress,
                "message": message,
                "result_id": result_id,
            }

            headers = {
                "Content-Type": "application/json",
                "X-Job-ID": job_id,
            }

            if job.webhook_secret:
                payload_str = json.dumps(payload, sort_keys=True)
                signature = hmac.new(
                    job.webhook_secret.encode(),
                    payload_str.encode(),
                    hashlib.sha256,
                ).hexdigest()
                headers["X-Webhook-Signature"] = f"sha256={signature}"

            response = requests.post(
                job.webhook_url,
                json=payload,
                headers=headers,
                timeout=30,
            )

            logger.info(f"Webhook V2 triggered for job {job_id}: {response.status_code}")

        except Exception as e:
            logger.error(f"Failed to trigger webhook V2 for job {job_id}: {e}")


@app.task
def cleanup_failed_tasks():
    """Clean up old failed tasks and temporary files."""

    with session_scope() as db:
        try:
            cutoff_date = datetime.utcnow() - timedelta(hours=24)

            old_failed_jobs = (
                db.query(GenerationJob)
                .filter(
                    GenerationJob.status == JobStatus.FAILED,
                    GenerationJob.completed_at.isnot(None),
                    GenerationJob.completed_at < cutoff_date,
                )
                .all()
            )

            for job in old_failed_jobs:
                logger.info(f"Cleaning up old failed job {job.id}")

                if job.result_id:
                    file_path = Path(settings.videos_dir) / f"{job.result_id}.*"
                    for fp in file_path.parent.glob(file_path.name):
                        try:
                            fp.unlink()
                            logger.info(f"Cleaned up file {fp}")
                        except Exception as e:
                            logger.warning(f"Failed to clean up file {fp}: {e}")

                db.delete(job)

            db.commit()
            logger.info(f"Cleaned up {len(old_failed_jobs)} old failed jobs")

        except Exception as e:
            logger.error(f"Error in cleanup_failed_tasks: {e}")
            db.rollback()


@app.task
def retry_pending_jobs():
    """Retry jobs that are stuck in pending state."""

    with session_scope() as db:
        try:
            cutoff_date = datetime.utcnow() - timedelta(hours=2)

            stuck_jobs = (
                db.query(GenerationJob)
                .filter(
                    GenerationJob.status == JobStatus.PENDING,
                    GenerationJob.created_at < cutoff_date,
                    GenerationJob.retry_count < GenerationJob.max_retries,
                )
                .all()
            )

            for job in stuck_jobs:
                logger.info(f"Retrying stuck job {job.id}")
                job.retry_count += 1
                process_video_generation.delay()

            db.commit()
            logger.info(f"Scheduled retry for {len(stuck_jobs)} stuck jobs")

        except Exception as e:
            logger.error(f"Error in retry_pending_jobs: {e}")
            db.rollback()


@app.task
def get_model_status():
    """Get status of all AI models."""
    try:
        processor = get_job_processor()
        if processor._factory is None:
            asyncio.run(processor.initialize())
        return processor.get_model_status()
    except Exception as e:
        logger.error(f"Error getting model status: {e}")
        return {"error": str(e)}


@app.task
def seed_model_configs():
    """Seed initial model configurations in the database."""
    with session_scope() as db:
        try:
            default_configs = [
                {
                    "model_name": "gemini",
                    "temperature": 0.8,
                    "parameters": {
                        "model_version": "gemini-pro-video",
                        "max_duration": 60,
                        "provider": "google",
                        "supported_features": ["text_to_video", "image_generation"],
                    }
                },
                {
                    "model_name": "banana",
                    "temperature": 0.85,
                    "parameters": {
                        "model_version": "banana-scaled",
                        "max_duration": 60,
                        "provider": "banana",
                        "supported_features": ["text_to_video", "image_to_video"],
                    }
                },
                {
                    "model_name": "sora",
                    "temperature": 0.75,
                    "parameters": {
                        "model_version": "sora-turbo",
                        "max_duration": 60,
                        "provider": "openai",
                        "supported_features": ["text_to_video"],
                    }
                },
                {
                    "model_name": "veo",
                    "temperature": 0.9,
                    "parameters": {
                        "model_version": "veo-2",
                        "max_duration": 60,
                        "provider": "google",
                        "supported_features": ["text_to_video", "image_to_video"],
                    }
                },
            ]

            for config_data in default_configs:
                existing = db.query(ModelConfig).filter(
                    ModelConfig.model_name == config_data["model_name"]
                ).first()

                if not existing:
                    model_config = ModelConfig(
                        model_name=config_data["model_name"],
                        temperature=config_data["temperature"],
                        parameters=config_data["parameters"],
                    )
                    db.add(model_config)
                    logger.info(f"Created model config: {config_data['model_name']}")

            db.commit()
            logger.info("Model configurations seeded successfully")
            return {"success": True}

        except Exception as e:
            logger.error(f"Error seeding model configs: {e}")
            db.rollback()
            return {"success": False, "error": str(e)}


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


# Import asyncio for async operations
import asyncio
