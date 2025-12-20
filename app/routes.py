from fastapi import APIRouter, UploadFile, File, HTTPException, Query
from fastapi.responses import FileResponse
from typing import Optional
import os

from app.models import (
    ImageToVideoRequest, TextToVideoRequest, ImageGenerationRequest,
    JobStatusResponse, GenerationResponse, ErrorResponse, DownloadResponse,
    JobStatus
)
from app.storage import JobStore, FileStore
from app.config import settings, get_logger

logger = get_logger(__name__)

router = APIRouter(prefix=settings.api_prefix)

# Initialize storage
job_store = JobStore(settings.logs_dir)
job_store.load_persisted_jobs()
file_store = FileStore(settings.uploads_dir, settings.allowed_extensions)


@router.post(
    "/image-to-video",
    response_model=GenerationResponse,
    responses={400: {"model": ErrorResponse}, 413: {"model": ErrorResponse}}
)
async def image_to_video(
    file: UploadFile = File(...),
    motion_intensity: float = 0.5,
    duration: int = 5,
    fps: int = 24
):
    """
    Convert an image to a video with motion.
    
    - **file**: Image file (JPG, PNG, GIF)
    - **motion_intensity**: Motion intensity (0.0-1.0)
    - **duration**: Video duration in seconds (1-60)
    - **fps**: Frames per second (1-60)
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
        
        # Create job
        job_id = job_store.create_job("image_to_video")
        job_store.update_job(
            job_id,
            file_id=file_id,
            motion_intensity=motion_intensity,
            duration=duration,
            fps=fps,
            message="Image to video conversion queued"
        )
        
        logger.info(f"Image to video job created: {job_id}")
        
        return GenerationResponse(
            job_id=job_id,
            status=JobStatus.PENDING,
            message="Image to video conversion queued for processing"
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in image_to_video: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post(
    "/text-to-video",
    response_model=GenerationResponse,
    responses={400: {"model": ErrorResponse}}
)
async def text_to_video(request: TextToVideoRequest):
    """
    Generate a video from a text prompt.
    
    - **prompt**: Text description of the video to generate
    - **duration**: Video duration in seconds (1-60)
    - **fps**: Frames per second (1-60)
    - **style**: Visual style (e.g., cinematic, anime, realistic)
    """
    try:
        # Create job
        job_id = job_store.create_job("text_to_video")
        job_store.update_job(
            job_id,
            prompt=request.prompt,
            duration=request.duration,
            fps=request.fps,
            style=request.style,
            message="Text to video generation queued"
        )
        
        logger.info(f"Text to video job created: {job_id}")
        
        return GenerationResponse(
            job_id=job_id,
            status=JobStatus.PENDING,
            message="Text to video generation queued for processing"
        )
    
    except Exception as e:
        logger.error(f"Error in text_to_video: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post(
    "/image-generation",
    response_model=GenerationResponse,
    responses={400: {"model": ErrorResponse}}
)
async def image_generation(request: ImageGenerationRequest):
    """
    Generate an image from a text prompt.
    
    - **prompt**: Text description of the image to generate
    - **style**: Visual style (e.g., realistic, abstract, anime)
    """
    try:
        # Create job
        job_id = job_store.create_job("image_generation")
        job_store.update_job(
            job_id,
            prompt=request.prompt,
            style=request.style,
            message="Image generation queued"
        )
        
        logger.info(f"Image generation job created: {job_id}")
        
        return GenerationResponse(
            job_id=job_id,
            status=JobStatus.PENDING,
            message="Image generation queued for processing"
        )
    
    except Exception as e:
        logger.error(f"Error in image_generation: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get(
    "/job-status/{job_id}",
    response_model=JobStatusResponse,
    responses={404: {"model": ErrorResponse}}
)
async def get_job_status(job_id: str):
    """
    Get the status of a processing job.
    
    - **job_id**: The unique job identifier
    """
    try:
        job = job_store.get_job(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")
        
        return JobStatusResponse(
            job_id=job["job_id"],
            status=JobStatus(job["status"]),
            progress=job.get("progress", 0),
            message=job.get("message"),
            result_id=job.get("result_id"),
            created_at=job["created_at"],
            updated_at=job["updated_at"]
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in get_job_status: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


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
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "environment": settings.environment,
        "version": settings.api_version
    }
