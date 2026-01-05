"""
AI Models Integration Layer

This module provides the integration between AI models and the job processing system.
"""

import os
import time
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Callable
import uuid

from app.config import get_logger
from app.database import session_scope, GenerationJob, GeneratedVideo, JobStatus, JobType
from app.ai_models.base import (
    ModelType, GenerationRequest, GenerationResult, ProgressUpdate,
    ModelParameters,
)
from app.ai_models.factory import ModelFactory, get_model_factory, init_model_factory
from app.ai_models.rate_limiter import rate_limiter, request_cache
from app.ai_models.config import ConfigManager

logger = get_logger(__name__)


class ContentGenerator:
    """High-level content generation interface."""
    
    def __init__(self, db_session=None):
        self._factory: Optional[ModelFactory] = None
        self._config_manager: Optional[ConfigManager] = None
        self._db_session = db_session
    
    async def initialize(self) -> bool:
        """Initialize the content generator."""
        if self._factory is None:
            self._factory = await init_model_factory(self._db_session)
        return self._factory is not None
    
    @property
    def factory(self) -> ModelFactory:
        """Get the model factory."""
        if self._factory is None:
            raise RuntimeError("ContentGenerator not initialized. Call initialize() first.")
        return self._factory
    
    def get_config_manager(self) -> ConfigManager:
        """Get the configuration manager."""
        if self._config_manager is None and self._db_session:
            self._config_manager = ConfigManager(self._db_session)
        elif self._config_manager is None:
            raise RuntimeError("No database session provided for ConfigManager")
        return self._config_manager
    
    async def generate_text_to_video(
        self,
        job_id: str,
        prompt: str,
        duration: int = 5,
        fps: int = 24,
        style: Optional[str] = None,
        webhook_url: Optional[str] = None,
        webhook_secret: Optional[str] = None,
        progress_callback: Optional[Callable[[ProgressUpdate], None]] = None,
    ) -> GenerationResult:
        """Generate text-to-video content.
        
        Args:
            job_id: Job identifier for tracking
            prompt: Text prompt for video generation
            duration: Video duration in seconds
            fps: Frames per second
            style: Visual style
            webhook_url: Callback URL
            webhook_secret: Webhook signing secret
            progress_callback: Progress callback function
            
        Returns:
            GenerationResult with video details
        """
        request = GenerationRequest(
            request_id=job_id,
            model_type=ModelType.TEXT_TO_VIDEO,
            prompt=prompt,
            duration=duration,
            fps=fps,
            style=style,
            parameters=ModelParameters(
                temperature=0.8,  # High temperature for creative outputs
                max_duration=duration,
                fps=fps,
            ),
            webhook_url=webhook_url,
            webhook_secret=webhook_secret,
            job_id=job_id,
        )
        
        return await self.factory.generate(request, progress_callback=progress_callback)
    
    async def generate_image_to_video(
        self,
        job_id: str,
        image_path: str,
        motion_intensity: float = 0.5,
        duration: int = 5,
        fps: int = 24,
        prompt: Optional[str] = None,
        webhook_url: Optional[str] = None,
        webhook_secret: Optional[str] = None,
        progress_callback: Optional[Callable[[ProgressUpdate], None]] = None,
    ) -> GenerationResult:
        """Generate image-to-video content.
        
        Args:
            job_id: Job identifier
            image_path: Path to input image
            motion_intensity: Motion intensity (0.0-1.0)
            duration: Video duration in seconds
            fps: Frames per second
            prompt: Optional prompt for video
            webhook_url: Callback URL
            webhook_secret: Webhook signing secret
            progress_callback: Progress callback function
            
        Returns:
            GenerationResult with video details
        """
        request = GenerationRequest(
            request_id=job_id,
            model_type=ModelType.IMAGE_TO_VIDEO,
            prompt=prompt,
            input_image_path=image_path,
            motion_intensity=motion_intensity,
            duration=duration,
            fps=fps,
            parameters=ModelParameters(
                temperature=0.85,  # High temperature for creative motion
                max_duration=duration,
                fps=fps,
                motion_bucket_id=int(motion_intensity * 255),
            ),
            webhook_url=webhook_url,
            webhook_secret=webhook_secret,
            job_id=job_id,
        )
        
        return await self.factory.generate(request, progress_callback=progress_callback)
    
    async def generate_image(
        self,
        job_id: str,
        prompt: str,
        width: int = 1024,
        height: int = 1024,
        style: Optional[str] = None,
        webhook_url: Optional[str] = None,
        webhook_secret: Optional[str] = None,
        progress_callback: Optional[Callable[[ProgressUpdate], None]] = None,
    ) -> GenerationResult:
        """Generate image from text prompt.
        
        Args:
            job_id: Job identifier
            prompt: Text prompt for image generation
            width: Image width
            height: Image height
            style: Image style
            webhook_url: Callback URL
            webhook_secret: Webhook signing secret
            progress_callback: Progress callback function
            
        Returns:
            GenerationResult with image details
        """
        request = GenerationRequest(
            request_id=job_id,
            model_type=ModelType.IMAGE_GENERATION,
            prompt=prompt,
            style=style,
            parameters=ModelParameters(
                temperature=0.8,  # High temperature for creative outputs
                width=width,
                height=height,
                guidance_scale=7.5,
                num_inference_steps=30,
            ),
            webhook_url=webhook_url,
            webhook_secret=webhook_secret,
            job_id=job_id,
        )
        
        return await self.factory.generate(request, progress_callback=progress_callback)
    
    def get_model_status(self) -> Dict[str, Any]:
        """Get status of all available models."""
        return self.factory.get_model_status()
    
    def clear_cache(self) -> None:
        """Clear the generation cache."""
        self.factory.clear_cache()
        request_cache.clear()


# Global content generator instance
_generator: Optional[ContentGenerator] = None


def get_content_generator(db_session=None) -> ContentGenerator:
    """Get or create the global content generator."""
    global _generator
    if _generator is None:
        _generator = ContentGenerator(db_session)
    return _generator


async def init_content_generator(db_session=None) -> ContentGenerator:
    """Initialize and return the content generator."""
    generator = get_content_generator(db_session)
    await generator.initialize()
    return generator


def create_progress_callback(job_id: str, db_session) -> Callable[[ProgressUpdate], None]:
    """Create a progress callback that updates the job in the database."""
    from app.database import GenerationJob
    from sqlalchemy.orm import Session
    
    def callback(progress_update: ProgressUpdate) -> None:
        try:
            # Create a new session for this callback
            with session_scope() as db:
                job = db.query(GenerationJob).filter(GenerationJob.id == job_id).first()
                if job:
                    job.progress = progress_update.progress
                    job.message = f"[{progress_update.stage}] {progress_update.message}"
                    db.commit()
        except Exception as e:
            logger.error(f"Error updating job progress: {e}")
    
    return callback


class JobProcessor:
    """Process generation jobs using AI models."""
    
    def __init__(self):
        self.generator: Optional[ContentGenerator] = None
    
    async def initialize(self) -> bool:
        """Initialize the job processor."""
        self.generator = await init_content_generator()
        return self.generator is not None
    
    async def process_job(self, job_id: str) -> Dict[str, Any]:
        """Process a single generation job.
        
        Args:
            job_id: The job ID to process
            
        Returns:
            Dict with processing results
        """
        with session_scope() as db:
            job = db.query(GenerationJob).filter(GenerationJob.id == job_id).first()
            
            if not job:
                return {"success": False, "error": f"Job {job_id} not found"}
            
            if job.status != JobStatus.PROCESSING:
                return {"success": False, "error": f"Job is not in PROCESSING state: {job.status}"}
            
            try:
                # Update progress
                job.progress = 5
                job.message = "Initializing AI model..."
                db.commit()
                
                # Create progress callback
                progress_cb = create_progress_callback(job_id, db)
                
                # Generate content based on job type
                result = await self._generate_for_job(job, db, progress_cb)
                
                if result.success:
                    return await self._handle_success(job, db, result, progress_cb)
                else:
                    return await self._handle_failure(job, db, result)
                    
            except Exception as e:
                logger.error(f"Error processing job {job_id}: {e}", exc_info=True)
                job.status = JobStatus.FAILED
                job.error_message = str(e)
                job.completed_at = datetime.utcnow()
                db.commit()
                
                return {"success": False, "error": str(e)}
    
    async def _generate_for_job(
        self,
        job: GenerationJob,
        db: Session,
        progress_cb: Callable[[ProgressUpdate], None]
    ) -> GenerationResult:
        """Generate content based on job type."""
        job_type_map = {
            JobType.TEXT_TO_VIDEO: self.generator.generate_text_to_video,
            JobType.IMAGE_TO_VIDEO: self.generator.generate_image_to_video,
            JobType.IMAGE_GENERATION: self.generator.generate_image,
        }
        
        generator_func = job_type_map.get(job.job_type)
        if not generator_func:
            raise ValueError(f"Unknown job type: {job.job_type}")
        
        common_kwargs = {
            "job_id": job.id,
            "webhook_url": job.webhook_url,
            "webhook_secret": job.webhook_secret,
            "progress_callback": progress_cb,
        }
        
        if job.job_type == JobType.TEXT_TO_VIDEO:
            return await generator_func(
                prompt=job.prompt or "",
                duration=job.duration or 5,
                fps=job.fps or 24,
                style=job.style,
                **common_kwargs
            )
        
        elif job.job_type == JobType.IMAGE_TO_VIDEO:
            # Get image path from storage
            from app.storage import FileStore
            from app.config import settings
            
            file_store = FileStore(Path(settings.uploads_dir), settings.allowed_extensions)
            image_path = file_store.get_file_path(job.file_id)
            
            return await generator_func(
                image_path=str(image_path) if image_path else "",
                motion_intensity=job.motion_intensity or 0.5,
                duration=job.duration or 5,
                fps=job.fps or 24,
                prompt=job.prompt,
                **common_kwargs
            )
        
        elif job.job_type == JobType.IMAGE_GENERATION:
            return await generator_func(
                prompt=job.prompt or "",
                style=job.style,
                **common_kwargs
            )
        
        raise ValueError(f"Unsupported job type: {job.job_type}")
    
    async def _handle_success(
        self,
        job: GenerationJob,
        db: Session,
        result: GenerationResult,
        progress_cb: Callable[[ProgressUpdate], None]
    ) -> Dict[str, Any]:
        """Handle successful generation."""
        # Save generated file
        output_id = result.result_id or str(uuid.uuid4())
        output_path = Path(result.output_path) if result.output_path else None
        
        # If we have a URL, download the file
        if result.output_url and not output_path:
            output_path = await self._download_output(result.output_url, output_id)
        
        # Update job
        job.progress = 100
        job.status = JobStatus.COMPLETED
        job.result_id = output_id
        job.output_path = str(output_path) if output_path else None
        job.message = "Content generation completed successfully"
        job.completed_at = datetime.utcnow()
        
        # Create video record
        video = GeneratedVideo(
            id=output_id,
            job_id=job.id,
            file_path=str(output_path) if output_path else "",
            file_size=result.file_size,
            duration=result.duration,
        )
        db.add(video)
        db.commit()
        
        progress_cb(ProgressUpdate(100, "complete", "Generation completed"))
        
        logger.info(f"Job {job.id} completed successfully with model {result.model_used}")
        
        return {
            "success": True,
            "result_id": output_id,
            "output_path": str(output_path),
            "model_used": result.model_used,
            "processing_time": result.processing_time,
        }
    
    async def _handle_failure(
        self,
        job: GenerationJob,
        db: Session,
        result: GenerationResult
    ) -> Dict[str, Any]:
        """Handle generation failure."""
        job.status = JobStatus.FAILED
        job.error_message = result.error_message or "Generation failed"
        job.error_details = result.error_details
        job.completed_at = datetime.utcnow()
        db.commit()
        
        logger.error(f"Job {job.id} failed: {result.error_message}")
        
        return {
            "success": False,
            "error": result.error_message,
            "error_details": result.error_details,
        }
    
    async def _download_output(self, url: str, output_id: str) -> Path:
        """Download generated content from URL."""
        import httpx
        from app.config import settings
        
        output_dir = Path(settings.videos_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        output_path = output_dir / f"{output_id}.mp4"
        
        async with httpx.AsyncClient() as client:
            response = await client.get(url, follow_redirects=True)
            response.raise_for_status()
            
            with open(output_path, "wb") as f:
                f.write(response.content)
        
        return output_path


# Global job processor
_job_processor: Optional[JobProcessor] = None


def get_job_processor() -> JobProcessor:
    """Get or create the global job processor."""
    global _job_processor
    if _job_processor is None:
        _job_processor = JobProcessor()
    return _job_processor
