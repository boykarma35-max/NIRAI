from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from enum import Enum


class JobStatus(str, Enum):
    """Enumeration for job statuses."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    TIMEOUT = "timeout"


class JobPriority(str, Enum):
    """Enumeration for job priorities."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class JobType(str, Enum):
    """Enumeration for job types."""
    IMAGE_TO_VIDEO = "image_to_video"
    TEXT_TO_VIDEO = "text_to_video"
    IMAGE_GENERATION = "image_generation"
    BATCH_JOB = "batch_job"


class ImageToVideoRequest(BaseModel):
    """Request model for image to video conversion."""
    motion_intensity: float = Field(default=0.5, ge=0.0, le=1.0, description="Motion intensity from 0 to 1")
    duration: int = Field(default=5, ge=1, le=60, description="Video duration in seconds")
    fps: int = Field(default=24, ge=1, le=60, description="Frames per second")
    priority: Optional[JobPriority] = Field(default=JobPriority.MEDIUM, description="Job priority")
    webhook_url: Optional[str] = Field(default=None, description="Webhook URL for status updates")
    webhook_secret: Optional[str] = Field(default=None, description="Secret for webhook signature")
    
    class Config:
        json_schema_extra = {
            "example": {
                "motion_intensity": 0.7,
                "duration": 10,
                "fps": 24,
                "priority": "medium"
            }
        }


class TextToVideoRequest(BaseModel):
    """Request model for text to video generation."""
    prompt: str = Field(..., min_length=1, max_length=500, description="Text prompt for video generation")
    duration: int = Field(default=5, ge=1, le=60, description="Video duration in seconds")
    fps: int = Field(default=24, ge=1, le=60, description="Frames per second")
    style: Optional[str] = Field(default="cinematic", description="Style of the video")
    priority: Optional[JobPriority] = Field(default=JobPriority.MEDIUM, description="Job priority")
    webhook_url: Optional[str] = Field(default=None, description="Webhook URL for status updates")
    webhook_secret: Optional[str] = Field(default=None, description="Secret for webhook signature")
    
    class Config:
        json_schema_extra = {
            "example": {
                "prompt": "A beautiful sunset over mountains",
                "duration": 10,
                "fps": 24,
                "style": "cinematic",
                "priority": "medium"
            }
        }


class ImageGenerationRequest(BaseModel):
    """Request model for image generation."""
    prompt: str = Field(..., min_length=1, max_length=500, description="Text prompt for image generation")
    style: Optional[str] = Field(default="realistic", description="Style of the image")
    priority: Optional[JobPriority] = Field(default=JobPriority.MEDIUM, description="Job priority")
    webhook_url: Optional[str] = Field(default=None, description="Webhook URL for status updates")
    webhook_secret: Optional[str] = Field(default=None, description="Secret for webhook signature")
    
    class Config:
        json_schema_extra = {
            "example": {
                "prompt": "A majestic lion in the savanna",
                "style": "realistic",
                "priority": "medium"
            }
        }


class BatchJobRequest(BaseModel):
    """Request model for batch job submission."""
    jobs: List[Dict[str, Any]] = Field(..., description="List of job configurations")
    priority: Optional[JobPriority] = Field(default=JobPriority.MEDIUM, description="Batch job priority")
    webhook_url: Optional[str] = Field(default=None, description="Webhook URL for batch status updates")
    
    class Config:
        json_schema_extra = {
            "example": {
                "jobs": [
                    {
                        "type": "text_to_video",
                        "prompt": "Sunset over mountains",
                        "duration": 10
                    },
                    {
                        "type": "image_generation",
                        "prompt": "Beautiful landscape"
                    }
                ],
                "priority": "high"
            }
        }


class JobStatusResponse(BaseModel):
    """Response model for job status."""
    job_id: str = Field(..., description="Unique job identifier")
    status: JobStatus = Field(..., description="Current job status")
    progress: int = Field(default=0, ge=0, le=100, description="Progress percentage")
    message: Optional[str] = Field(default=None, description="Status message")
    result_id: Optional[str] = Field(default=None, description="Result ID if completed")
    created_at: str = Field(..., description="Creation timestamp")
    updated_at: str = Field(..., description="Last update timestamp")
    priority: Optional[JobPriority] = Field(default=None, description="Job priority")
    retry_count: Optional[int] = Field(default=0, description="Number of retry attempts")
    error_message: Optional[str] = Field(default=None, description="Error message if failed")
    webhook_url: Optional[str] = Field(default=None, description="Webhook URL for this job")
    
    class Config:
        json_schema_extra = {
            "example": {
                "job_id": "550e8400-e29b-41d4-a716-446655440000",
                "status": "processing",
                "progress": 45,
                "message": "Processing video...",
                "priority": "high",
                "created_at": "2024-01-01T10:00:00Z",
                "updated_at": "2024-01-01T10:01:00Z"
            }
        }


class GenerationResponse(BaseModel):
    """Response model for generation requests."""
    job_id: str = Field(..., description="Unique job identifier")
    status: JobStatus = Field(..., description="Initial job status")
    message: str = Field(..., description="Response message")
    priority: Optional[JobPriority] = Field(default=None, description="Assigned priority")
    batch_id: Optional[str] = Field(default=None, description="Batch ID if part of a batch")
    estimated_time: Optional[int] = Field(default=None, description="Estimated processing time in seconds")
    
    class Config:
        json_schema_extra = {
            "example": {
                "job_id": "550e8400-e29b-41d4-a716-446655440000",
                "status": "pending",
                "message": "Job queued for processing",
                "priority": "medium",
                "estimated_time": 300
            }
        }


class BatchJobStatusResponse(BaseModel):
    """Response model for batch job status."""
    batch_id: str = Field(..., description="Unique batch identifier")
    status: JobStatus = Field(..., description="Current batch status")
    job_count: int = Field(..., description="Total number of jobs in batch")
    completed_count: int = Field(default=0, description="Number of completed jobs")
    failed_count: int = Field(default=0, description="Number of failed jobs")
    progress: int = Field(default=0, ge=0, le=100, description="Overall progress percentage")
    jobs: List[JobStatusResponse] = Field(default=[], description="Individual job statuses")
    created_at: str = Field(..., description="Creation timestamp")
    updated_at: str = Field(..., description="Last update timestamp")
    
    class Config:
        json_schema_extra = {
            "example": {
                "batch_id": "550e8400-e29b-41d4-a716-446655440000",
                "status": "processing",
                "job_count": 5,
                "completed_count": 2,
                "failed_count": 0,
                "progress": 40,
                "created_at": "2024-01-01T10:00:00Z",
                "updated_at": "2024-01-01T10:05:00Z"
            }
        }


class ErrorResponse(BaseModel):
    """Response model for error responses."""
    error: str = Field(..., description="Error type")
    message: str = Field(..., description="Error message")
    detail: Optional[str] = Field(default=None, description="Additional error details")
    
    class Config:
        json_schema_extra = {
            "example": {
                "error": "ValidationError",
                "message": "Invalid request parameters",
                "detail": "Motion intensity must be between 0 and 1"
            }
        }


class DownloadResponse(BaseModel):
    """Response model for download information."""
    video_id: str = Field(..., description="Video identifier")
    filename: str = Field(..., description="File name")
    size: int = Field(..., description="File size in bytes")
    mime_type: str = Field(..., description="MIME type of the file")


class WebhookPayload(BaseModel):
    """Webhook payload model for job status updates."""
    job_id: str = Field(..., description="Job identifier")
    status: JobStatus = Field(..., description="Current job status")
    progress: int = Field(..., description="Progress percentage")
    message: Optional[str] = Field(default=None, description="Status message")
    result_id: Optional[str] = Field(default=None, description="Result ID if completed")
    created_at: str = Field(..., description="Creation timestamp")
    updated_at: str = Field(..., description="Last update timestamp")
    webhook_secret: Optional[str] = Field(default=None, description="Webhook secret for verification")
    
    class Config:
        json_schema_extra = {
            "example": {
                "job_id": "550e8400-e29b-41d4-a716-446655440000",
                "status": "completed",
                "progress": 100,
                "message": "Video generation completed successfully",
                "result_id": "video-12345.mp4"
            }
        }


class QueueStatsResponse(BaseModel):
    """Response model for queue statistics."""
    total_pending: int = Field(..., description="Total pending jobs")
    total_processing: int = Field(..., description="Total processing jobs")
    total_completed: int = Field(..., description="Total completed jobs")
    total_failed: int = Field(..., description="Total failed jobs")
    average_wait_time: Optional[float] = Field(default=None, description="Average wait time in seconds")
    queue_length_by_priority: Dict[str, int] = Field(default={}, description="Queue length by priority level")
    
    class Config:
        json_schema_extra = {
            "example": {
                "total_pending": 42,
                "total_processing": 8,
                "total_completed": 156,
                "total_failed": 3,
                "average_wait_time": 45.2,
                "queue_length_by_priority": {
                    "critical": 2,
                    "high": 10,
                    "medium": 20,
                    "low": 10
                }
            }
        }
