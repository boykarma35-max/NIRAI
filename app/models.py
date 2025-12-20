from pydantic import BaseModel, Field, field_validator
from typing import Optional
from enum import Enum
import uuid


class JobStatus(str, Enum):
    """Enumeration for job statuses."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class ImageToVideoRequest(BaseModel):
    """Request model for image to video conversion."""
    motion_intensity: float = Field(default=0.5, ge=0.0, le=1.0, description="Motion intensity from 0 to 1")
    duration: int = Field(default=5, ge=1, le=60, description="Video duration in seconds")
    fps: int = Field(default=24, ge=1, le=60, description="Frames per second")
    
    class Config:
        json_schema_extra = {
            "example": {
                "motion_intensity": 0.7,
                "duration": 10,
                "fps": 24
            }
        }


class TextToVideoRequest(BaseModel):
    """Request model for text to video generation."""
    prompt: str = Field(..., min_length=1, max_length=500, description="Text prompt for video generation")
    duration: int = Field(default=5, ge=1, le=60, description="Video duration in seconds")
    fps: int = Field(default=24, ge=1, le=60, description="Frames per second")
    style: Optional[str] = Field(default="cinematic", description="Style of the video")
    
    class Config:
        json_schema_extra = {
            "example": {
                "prompt": "A beautiful sunset over mountains",
                "duration": 10,
                "fps": 24,
                "style": "cinematic"
            }
        }


class ImageGenerationRequest(BaseModel):
    """Request model for image generation."""
    prompt: str = Field(..., min_length=1, max_length=500, description="Text prompt for image generation")
    style: Optional[str] = Field(default="realistic", description="Style of the image")
    
    class Config:
        json_schema_extra = {
            "example": {
                "prompt": "A majestic lion in the savanna",
                "style": "realistic"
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
    
    class Config:
        json_schema_extra = {
            "example": {
                "job_id": "550e8400-e29b-41d4-a716-446655440000",
                "status": "processing",
                "progress": 45,
                "message": "Processing video...",
                "created_at": "2024-01-01T10:00:00Z",
                "updated_at": "2024-01-01T10:01:00Z"
            }
        }


class GenerationResponse(BaseModel):
    """Response model for generation requests."""
    job_id: str = Field(..., description="Unique job identifier")
    status: JobStatus = Field(..., description="Initial job status")
    message: str = Field(..., description="Response message")
    
    class Config:
        json_schema_extra = {
            "example": {
                "job_id": "550e8400-e29b-41d4-a716-446655440000",
                "status": "pending",
                "message": "Job queued for processing"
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
