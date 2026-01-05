from fastapi import APIRouter, UploadFile, File, HTTPException, Query, Depends, status
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session
from typing import Optional, List, Dict, Any
from pathlib import Path
import uuid
from datetime import datetime

from app.models import (
    ImageToVideoRequest, TextToVideoRequest, ImageGenerationRequest, BatchJobRequest,
    JobStatusResponse, GenerationResponse, ErrorResponse, DownloadResponse,
    JobStatus, JobPriority, JobType, BatchJobStatusResponse, QueueStatsResponse
)
from app.database import get_db, GenerationJob, BatchJob, SYSTEM_USER_ID
from app.storage import FileStore
from app.config import settings, get_logger
from app.worker import process_video_generation, trigger_webhook

logger = get_logger(__name__)

router = APIRouter(prefix=settings.api_prefix)

# Initialize file store
file_store = FileStore(settings.uploads_dir, settings.allowed_extensions)


def estimate_processing_time(job_type: str, duration: int = 5) -> int:
    """Estimate processing time in seconds based on job type and parameters."""
    base_times = {
        "image_to_video": 30,
        "text_to_video": 60,
        "image_generation": 15
    }
    base_time = base_times.get(job_type, 30)
    
    # Add duration factor (longer videos take more time)
    duration_factor = min(duration / 5, 3)  # Cap at 3x for very long videos
    
    return int(base_time * duration_factor)


@router.post(
    "/image-to-video",
    response_model=GenerationResponse,
    responses={400: {"model": ErrorResponse}, 413: {"model": ErrorResponse}}
)
async def image_to_video(
    file: UploadFile = File(...),
    motion_intensity: float = Query(0.5, ge=0.0, le=1.0),
    duration: int = Query(5, ge=1, le=60),
    fps: int = Query(24, ge=1, le=60),
    priority: JobPriority = Query(JobPriority.MEDIUM),
    webhook_url: Optional[str] = Query(None),
    webhook_secret: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    """
    Convert an image to a video with motion.
    
    - **file**: Image file (JPG, PNG, GIF)
    - **motion_intensity**: Motion intensity (0.0-1.0)
    - **duration**: Video duration in seconds (1-60)
    - **fps**: Frames per second (1-60)
    - **priority**: Job priority level
    - **webhook_url**: Optional webhook URL for status updates
    - **webhook_secret**: Optional secret for webhook signatures
    """
    try:
        # Validate file size
        file_data = await file.read()
        if len(file_data) > settings.max_upload_size:
            raise HTTPException(
                status_code=413,
                detail=f"File too large. Maximum size: {settings.max_upload_size} bytes"
            )
        
        # Validate request parameters
        if not (0.0 <= motion_intensity <= 1.0):
            raise HTTPException(status_code=400, detail="Motion intensity must be between 0 and 1")
        if not (1 <= duration <= 60):
            raise HTTPException(status_code=400, detail="Duration must be between 1 and 60 seconds")
        if not (1 <= fps <= 60):
            raise HTTPException(status_code=400, detail="FPS must be between 1 and 60")
        
        # Save file
        file_id = file_store.save_file(file_data, file.filename)
        if not file_id:
            raise HTTPException(status_code=400, detail="Invalid file format")
        
        # Create job in database
        job_id = str(uuid.uuid4())
        job = GenerationJob(
            id=job_id,
            user_id=SYSTEM_USER_ID,
            job_type=JobType.IMAGE_TO_VIDEO,
            status=JobStatus.PENDING,
            priority=priority,
            input_data={
                "file_id": file_id,
                "motion_intensity": motion_intensity,
                "duration": duration,
                "fps": fps,
            },
            output_path=None,
            file_id=file_id,
            motion_intensity=motion_intensity,
            duration=duration,
            fps=fps,
            progress=0,
            message="Image to video conversion queued",
            retry_count=0,
            max_retries=settings.max_retries,
            webhook_url=webhook_url,
            webhook_secret=webhook_secret,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        db.add(job)
        db.commit()
        
        # Queue job for processing
        process_video_generation.delay()
        
        logger.info(f"Image to video job created: {job_id}")
        
        return GenerationResponse(
            job_id=job_id,
            status=JobStatus.PENDING,
            message="Image to video conversion queued for processing",
            priority=priority,
            estimated_time=estimate_processing_time("image_to_video", duration)
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in image_to_video: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")
    finally:
        db.close()


@router.post(
    "/text-to-video",
    response_model=GenerationResponse,
    responses={400: {"model": ErrorResponse}}
)
async def text_to_video(
    request: TextToVideoRequest,
    db: Session = Depends(get_db)
):
    """
    Generate a video from a text prompt.
    
    - **prompt**: Text description of the video to generate
    - **duration**: Video duration in seconds (1-60)
    - **fps**: Frames per second (1-60)
    - **style**: Visual style (e.g., cinematic, anime, realistic)
    - **priority**: Job priority level
    - **webhook_url**: Optional webhook URL for status updates
    - **webhook_secret**: Optional secret for webhook signatures
    """
    try:
        # Create job in database
        job_id = str(uuid.uuid4())
        job = GenerationJob(
            id=job_id,
            user_id=SYSTEM_USER_ID,
            job_type=JobType.TEXT_TO_VIDEO,
            status=JobStatus.PENDING,
            priority=request.priority or JobPriority.MEDIUM,
            input_data={
                "prompt": request.prompt,
                "duration": request.duration,
                "fps": request.fps,
                "style": request.style,
            },
            output_path=None,
            prompt=request.prompt,
            duration=request.duration,
            fps=request.fps,
            style=request.style,
            progress=0,
            message="Text to video generation queued",
            retry_count=0,
            max_retries=settings.max_retries,
            webhook_url=request.webhook_url,
            webhook_secret=request.webhook_secret,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        db.add(job)
        db.commit()
        
        # Queue job for processing
        process_video_generation.delay()
        
        logger.info(f"Text to video job created: {job_id}")
        
        return GenerationResponse(
            job_id=job_id,
            status=JobStatus.PENDING,
            message="Text to video generation queued for processing",
            priority=request.priority or JobPriority.MEDIUM,
            estimated_time=estimate_processing_time("text_to_video", request.duration)
        )
    
    except Exception as e:
        logger.error(f"Error in text_to_video: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")
    finally:
        db.close()


@router.post(
    "/image-generation",
    response_model=GenerationResponse,
    responses={400: {"model": ErrorResponse}}
)
async def image_generation(
    request: ImageGenerationRequest,
    db: Session = Depends(get_db)
):
    """
    Generate an image from a text prompt.
    
    - **prompt**: Text description of the image to generate
    - **style**: Visual style (e.g., realistic, abstract, anime)
    - **priority**: Job priority level
    - **webhook_url**: Optional webhook URL for status updates
    - **webhook_secret**: Optional secret for webhook signatures
    """
    try:
        # Create job in database
        job_id = str(uuid.uuid4())
        job = GenerationJob(
            id=job_id,
            user_id=SYSTEM_USER_ID,
            job_type=JobType.IMAGE_GENERATION,
            status=JobStatus.PENDING,
            priority=request.priority or JobPriority.MEDIUM,
            input_data={
                "prompt": request.prompt,
                "style": request.style,
            },
            output_path=None,
            prompt=request.prompt,
            style=request.style,
            progress=0,
            message="Image generation queued",
            retry_count=0,
            max_retries=settings.max_retries,
            webhook_url=request.webhook_url,
            webhook_secret=request.webhook_secret,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        db.add(job)
        db.commit()
        
        # Queue job for processing
        process_video_generation.delay()
        
        logger.info(f"Image generation job created: {job_id}")
        
        return GenerationResponse(
            job_id=job_id,
            status=JobStatus.PENDING,
            message="Image generation queued for processing",
            priority=request.priority or JobPriority.MEDIUM,
            estimated_time=estimate_processing_time("image_generation")
        )
    
    except Exception as e:
        logger.error(f"Error in image_generation: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")
    finally:
        db.close()


@router.post(
    "/batch-jobs",
    response_model=GenerationResponse,
    responses={400: {"model": ErrorResponse}}
)
async def create_batch_job(
    request: BatchJobRequest,
    db: Session = Depends(get_db)
):
    """
    Submit a batch of multiple generation jobs.
    
    - **jobs**: List of job configurations
    - **priority**: Batch job priority
    - **webhook_url**: Optional webhook URL for batch status updates
    """
    try:
        if not request.jobs:
            raise HTTPException(status_code=400, detail="Batch job list cannot be empty")
        
        # Create batch record
        batch_id = str(uuid.uuid4())
        batch_job = BatchJob(
            id=batch_id,
            status=JobStatus.PENDING,
            priority=request.priority or JobPriority.MEDIUM,
            job_count=len(request.jobs),
            completed_count=0,
            failed_count=0,
            progress=0,
            message="Batch job queued",
            webhook_url=request.webhook_url,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        db.add(batch_job)
        
        # Create individual jobs
        created_jobs = []
        for job_data in request.jobs:
            job_id = str(uuid.uuid4())
            job_type = job_data.get("type", "text_to_video")
            
            job = GenerationJob(
                id=job_id,
                user_id=SYSTEM_USER_ID,
                job_type=JobType(job_type),
                status=JobStatus.PENDING,
                priority=request.priority or JobPriority.MEDIUM,
                input_data=job_data,
                output_path=None,
                batch_id=batch_id,
                prompt=job_data.get("prompt"),
                duration=job_data.get("duration", 5),
                fps=job_data.get("fps", 24),
                style=job_data.get("style"),
                motion_intensity=job_data.get("motion_intensity", 0.5),
                progress=0,
                message="Job queued as part of batch",
                retry_count=0,
                max_retries=settings.max_retries,
                webhook_url=job_data.get("webhook_url"),
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            
            db.add(job)
            created_jobs.append(job)
        
        db.commit()
        
        # Queue batch for processing
        for _ in created_jobs:
            process_video_generation.delay()
        
        logger.info(f"Batch job created: {batch_id} with {len(created_jobs)} jobs")
        
        return GenerationResponse(
            job_id=batch_id,
            status=JobStatus.PENDING,
            message=f"Batch job queued with {len(created_jobs)} individual jobs",
            priority=request.priority or JobPriority.MEDIUM,
            batch_id=batch_id,
            estimated_time=estimate_processing_time("batch_job") * len(created_jobs)
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in create_batch_job: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")
    finally:
        db.close()


@router.get(
    "/job-status/{job_id}",
    response_model=JobStatusResponse,
    responses={404: {"model": ErrorResponse}}
)
async def get_job_status(
    job_id: str,
    db: Session = Depends(get_db)
):
    """
    Get the status of a processing job.
    
    - **job_id**: The unique job identifier
    """
    try:
        job = db.query(GenerationJob).filter(GenerationJob.id == job_id).first()
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")
        
        return JobStatusResponse(
            job_id=job.id,
            status=JobStatus(job.status),
            progress=job.progress,
            message=job.message,
            result_id=job.result_id,
            created_at=job.created_at.isoformat() if job.created_at else "",
            updated_at=job.updated_at.isoformat() if job.updated_at else "",
            priority=JobPriority(job.priority) if job.priority else None,
            retry_count=job.retry_count,
            error_message=job.error_message,
            webhook_url=job.webhook_url
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in get_job_status: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")
    finally:
        db.close()


@router.get(
    "/batch-status/{batch_id}",
    response_model=BatchJobStatusResponse,
    responses={404: {"model": ErrorResponse}}
)
async def get_batch_status(
    batch_id: str,
    db: Session = Depends(get_db)
):
    """
    Get the status of a batch job.
    
    - **batch_id**: The unique batch identifier
    """
    try:
        batch = db.query(BatchJob).filter(BatchJob.id == batch_id).first()
        if not batch:
            raise HTTPException(status_code=404, detail="Batch not found")
        
        # Get all jobs in the batch
        jobs = db.query(GenerationJob).filter(GenerationJob.batch_id == batch_id).all()
        
        job_responses = [
            JobStatusResponse(
                job_id=job.id,
                status=JobStatus(job.status),
                progress=job.progress,
                message=job.message,
                result_id=job.result_id,
                created_at=job.created_at.isoformat() if job.created_at else "",
                updated_at=job.updated_at.isoformat() if job.updated_at else "",
                priority=JobPriority(job.priority) if job.priority else None,
                retry_count=job.retry_count,
                error_message=job.error_message
            )
            for job in jobs
        ]
        
        return BatchJobStatusResponse(
            batch_id=batch.id,
            status=JobStatus(batch.status),
            job_count=batch.job_count,
            completed_count=batch.completed_count,
            failed_count=batch.failed_count,
            progress=batch.progress,
            jobs=job_responses,
            created_at=batch.created_at.isoformat() if batch.created_at else "",
            updated_at=batch.updated_at.isoformat() if batch.updated_at else ""
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in get_batch_status: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")
    finally:
        db.close()


@router.get(
    "/queue-stats",
    response_model=QueueStatsResponse
)
async def get_queue_stats(db: Session = Depends(get_db)):
    """
    Get statistics about the job queue.
    """
    try:
        # Get counts by status
        total_pending = db.query(GenerationJob).filter(
            GenerationJob.status == JobStatus.PENDING
        ).count()
        
        total_processing = db.query(GenerationJob).filter(
            GenerationJob.status == JobStatus.PROCESSING
        ).count()
        
        total_completed = db.query(GenerationJob).filter(
            GenerationJob.status == JobStatus.COMPLETED
        ).count()
        
        total_failed = db.query(GenerationJob).filter(
            GenerationJob.status == JobStatus.FAILED
        ).count()
        
        # Get queue length by priority
        queue_length_by_priority = {}
        for priority in JobPriority:
            count = db.query(GenerationJob).filter(
                GenerationJob.status == JobStatus.PENDING,
                GenerationJob.priority == priority
            ).count()
            queue_length_by_priority[priority.value] = count
        
        # Calculate average wait time for pending jobs
        pending_jobs = db.query(GenerationJob).filter(
            GenerationJob.status == JobStatus.PENDING
        ).all()
        
        if pending_jobs:
            now = datetime.utcnow()
            wait_times = [(now - job.created_at).total_seconds() for job in pending_jobs]
            average_wait_time = sum(wait_times) / len(wait_times)
        else:
            average_wait_time = 0.0
        
        return QueueStatsResponse(
            total_pending=total_pending,
            total_processing=total_processing,
            total_completed=total_completed,
            total_failed=total_failed,
            average_wait_time=average_wait_time,
            queue_length_by_priority=queue_length_by_priority
        )
    
    except Exception as e:
        logger.error(f"Error in get_queue_stats: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")
    finally:
        db.close()


@router.get(
    "/download/{video_id}",
    responses={
        404: {"model": ErrorResponse},
        200: {"content": {"application/octet-stream": {}}}
    }
)
async def download_video(video_id: str):
    """
    Download a generated video.
    
    - **video_id**: The unique video identifier
    """
    try:
        video_path = settings.videos_dir / video_id
        
        # Look for the actual file with any extension
        video_file = None
        for filepath in settings.videos_dir.glob(f"{video_id}*"):
            video_file = filepath
            break
        
        if not video_file or not video_file.exists():
            logger.warning(f"Video {video_id} not found")
            raise HTTPException(status_code=404, detail="Video not found")
        
        logger.info(f"Downloading video: {video_id}")
        
        return FileResponse(
            path=video_file,
            filename=video_file.name,
            media_type="video/mp4"
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in download_video: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/health")
async def health_check(db: Session = Depends(get_db)):
    """Health check endpoint."""
    try:
        # Test database connection
        db.execute(text("SELECT 1"))
        
        return {
            "status": "healthy",
            "environment": settings.environment,
            "version": settings.api_version,
            "queue_system": "operational",
            "database": "connected"
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {
            "status": "unhealthy",
            "environment": settings.environment,
            "version": settings.api_version,
            "error": str(e)
        }
    finally:
        db.close()


@router.get("/models/status")
async def get_models_status():
    """Get status of all AI models.
    
    Returns the health status, capabilities, and metrics for each available model.
    """
    try:
        from app.ai_models.integration import get_content_generator
        
        generator = get_content_generator()
        
        # Initialize if not already done
        if generator._factory is None:
            import asyncio
            asyncio.run(generator.initialize())
        
        return {
            "models": generator.get_model_status(),
            "cache_stats": {
                "enabled": settings.cache_enabled,
                "ttl": settings.cache_ttl,
            },
            "rate_limiting": {
                "enabled": settings.rate_limit_enabled,
            }
        }
    
    except Exception as e:
        logger.error(f"Error getting model status: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get model status: {str(e)}")


@router.get("/models/configs")
async def get_model_configs(db: Session = Depends(get_db)):
    """Get all model configurations stored in the database.
    
    Returns the configuration for each AI model including temperature and parameters.
    """
    try:
        from app.database import ModelConfig
        from app.ai_models.config import ConfigManager
        
        config_manager = ConfigManager(db)
        configs = config_manager.get_all_configs()
        
        return {
            "configs": [
                {
                    "model_name": c.model_name,
                    "provider": c.provider,
                    "temperature": c.temperature,
                    "parameters": c.parameters,
                    "source": c.source.value if hasattr(c.source, 'value') else c.source,
                    "enabled": c.enabled,
                    "priority": c.priority,
                }
                for c in configs
            ]
        }
    
    except Exception as e:
        logger.error(f"Error getting model configs: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get model configs: {str(e)}")
    finally:
        db.close()


@router.post("/models/seed-configs")
async def seed_model_configs(db: Session = Depends(get_db)):
    """Seed default model configurations in the database.
    
    Creates initial configurations for all supported AI models.
    """
    try:
        from app.ai_models.config import ConfigManager
        
        config_manager = ConfigManager(db)
        config_manager.initialize_default_configs()
        
        return {
            "success": True,
            "message": "Model configurations seeded successfully"
        }
    
    except Exception as e:
        logger.error(f"Error seeding model configs: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to seed model configs: {str(e)}")
    finally:
        db.close()