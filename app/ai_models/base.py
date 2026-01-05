"""
Abstract Base Class for AI Models

This module defines the base interface that all AI model implementations must follow.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, AsyncIterator
from datetime import datetime


class ModelType(str, Enum):
    """Enumeration of supported model types."""
    TEXT_TO_VIDEO = "text_to_video"
    IMAGE_TO_VIDEO = "image_to_video"
    IMAGE_GENERATION = "image_generation"


class ModelProvider(str, Enum):
    """Enumeration of AI model providers."""
    GEMINI = "gemini"
    BANANA = "banana"
    SORA = "sora"
    VEO = "veo"
    OPEN_SOURCE_ALTERNATIVES = "open_source"


class ModelCapability(str, Enum):
    """Enumeration of model capabilities."""
    ASYNC_PROCESSING = "async_processing"
    STREAMING = "streaming"
    BATCH_PROCESSING = "batch_processing"
    WEBHOOK_CALLBACKS = "webhook_callbacks"
    PROGRESS_TRACKING = "progress_tracking"


@dataclass
class ModelParameters:
    """Configuration parameters for model inference."""
    temperature: float = 0.8  # High temperature for creative outputs (0.7-0.9)
    max_tokens: Optional[int] = None  # For text/image generation
    max_duration: Optional[int] = None  # For video generation (seconds)
    fps: int = 24  # Frames per second for video
    width: Optional[int] = None  # Output width
    height: Optional[int] = None  # Output height
    guidance_scale: Optional[float] = None  # Prompt adherence strength
    num_inference_steps: Optional[int] = None  # Diffusion steps
    motion_bucket_id: Optional[int] = None  # For image-to-video motion control
    sampling_method: str = "default"  # Sampling method
    seed: Optional[int] = None  # Random seed for reproducibility
    model_version: Optional[str] = None  # Specific model version to use
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert parameters to dictionary, excluding None values."""
        return {
            k: v for k, v in {
                "temperature": self.temperature,
                "max_tokens": self.max_tokens,
                "max_duration": self.max_duration,
                "fps": self.fps,
                "width": self.width,
                "height": self.height,
                "guidance_scale": self.guidance_scale,
                "num_inference_steps": self.num_inference_steps,
                "motion_bucket_id": self.motion_bucket_id,
                "sampling_method": self.sampling_method,
                "seed": self.seed,
                "model_version": self.model_version,
            }.items() if v is not None
        }


@dataclass
class GenerationResult:
    """Result from a generation request."""
    success: bool
    result_id: Optional[str] = None  # Unique identifier for the generated content
    output_url: Optional[str] = None  # URL to access the generated content
    output_path: Optional[str] = None  # Local file path if saved
    file_size: Optional[int] = None  # Size in bytes
    duration: Optional[float] = None  # Duration in seconds (for video)
    width: Optional[int] = None  # Video/image width
    height: Optional[int] = None  # Video/image height
    metadata: Dict[str, Any] = field(default_factory=dict)
    error_message: Optional[str] = None
    error_details: Optional[Dict[str, Any]] = None
    processing_time: Optional[float] = None  # Time taken to generate
    model_used: Optional[str] = None  # Which model generated this
    generated_at: Optional[datetime] = None


@dataclass
class GenerationRequest:
    """Request for content generation."""
    request_id: str  # Unique request identifier
    model_type: ModelType
    prompt: Optional[str] = None  # Text prompt
    input_image_path: Optional[str] = None  # Path to input image (for image-to-video)
    input_image_url: Optional[str] = None  # URL to input image
    style: Optional[str] = None  # Style reference or description
    motion_intensity: float = 0.5  # Motion intensity for image-to-video (0.0-1.0)
    duration: int = 5  # Duration in seconds
    fps: int = 24  # Frames per second
    parameters: ModelParameters = field(default_factory=ModelParameters)
    webhook_url: Optional[str] = None  # Callback URL when complete
    webhook_secret: Optional[str] = None  # Secret for webhook signing
    priority: int = 0  # Priority for queue processing
    batch_id: Optional[str] = None  # Batch job ID if part of batch
    job_id: Optional[str] = None  # Associated job ID for tracking


@dataclass
class ProgressUpdate:
    """Progress update during generation."""
    progress: int  # 0-100
    stage: str  # Current processing stage
    message: str  # Human-readable status message
    details: Dict[str, Any] = field(default_factory=dict)


class RateLimitInfo:
    """Rate limit information from API responses."""
    remaining: int
    limit: int
    reset_at: Optional[datetime] = None
    retry_after: Optional[int] = None  # Seconds to wait before retrying


class AIModelError(Exception):
    """Base exception for AI model errors."""
    
    def __init__(self, message: str, provider: str, error_code: Optional[str] = None, 
                 details: Optional[Dict[str, Any]] = None):
        self.message = message
        self.provider = provider
        self.error_code = error_code
        self.details = details or {}
        super().__init__(message)


class ModelAuthenticationError(AIModelError):
    """Authentication error with model API."""
    pass


class ModelRateLimitError(AIModelError):
    """Rate limit exceeded for model API."""
    
    def __init__(self, message: str, provider: str, rate_limit_info: Optional[RateLimitInfo] = None):
        super().__init__(message, provider)
        self.rate_limit_info = rate_limit_info


class ModelTimeoutError(AIModelError):
    """Timeout during model inference."""
    pass


class ModelUnavailableError(AIModelError):
    """Model service is temporarily unavailable."""
    pass


class BaseAIModel(ABC):
    """Abstract base class for all AI model implementations."""
    
    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Return the name of the model provider."""
        pass
    
    @property
    @abstractmethod
    def supported_model_types(self) -> List[ModelType]:
        """Return list of supported model types."""
        pass
    
    @property
    @abstractmethod
    def capabilities(self) -> List[ModelCapability]:
        """Return list of supported capabilities."""
        pass
    
    @abstractmethod
    async def initialize(self) -> bool:
        """Initialize the model connection. Returns True if successful."""
        pass
    
    @abstractmethod
    async def validate_connection(self) -> bool:
        """Validate API connection and credentials. Returns True if valid."""
        pass
    
    @abstractmethod
    async def generate(
        self, 
        request: GenerationRequest,
        progress_callback: Optional[callable] = None
    ) -> GenerationResult:
        """Generate content based on the request.
        
        Args:
            request: The generation request
            progress_callback: Optional callback for progress updates
            
        Returns:
            GenerationResult with the generated content or error
        """
        pass
    
    async def generate_streaming(
        self, 
        request: GenerationRequest
    ) -> AsyncIterator[ProgressUpdate]:
        """Generate content with streaming progress updates.
        
        Yields:
            ProgressUpdate instances as generation progresses
        """
        # Default implementation - yield single completion
        result = await self.generate(request)
        if result.success:
            yield ProgressUpdate(
                progress=100,
                stage="complete",
                message="Generation completed"
            )
        else:
            yield ProgressUpdate(
                progress=0,
                stage="error",
                message=result.error_message or "Generation failed"
            )
    
    @abstractmethod
    async def cancel_generation(self, request_id: str) -> bool:
        """Cancel an ongoing generation request.
        
        Args:
            request_id: The request ID to cancel
            
        Returns:
            True if cancelled successfully
        """
        pass
    
    @abstractmethod
    def get_rate_limit_status(self) -> Optional[RateLimitInfo]:
        """Get current rate limit status."""
        pass
    
    @abstractmethod
    async def health_check(self) -> bool:
        """Check if the model service is healthy."""
        pass
    
    def is_available(self) -> bool:
        """Check if model is available for use."""
        try:
            import asyncio
            return asyncio.get_event_loop().run_until_complete(self.validate_connection())
        except Exception:
            return False
    
    def supports_model_type(self, model_type: ModelType) -> bool:
        """Check if model supports a specific model type."""
        return model_type in self.supported_model_types
    
    def supports_capability(self, capability: ModelCapability) -> bool:
        """Check if model supports a specific capability."""
        return capability in self.capabilities
    
    def get_default_parameters(self) -> ModelParameters:
        """Get default parameters for this model."""
        return ModelParameters(
            temperature=0.8,  # High temperature for creative outputs
            sampling_method="default"
        )
    
    def merge_parameters(self, custom: Optional[ModelParameters] = None) -> ModelParameters:
        """Merge custom parameters with defaults."""
        defaults = self.get_default_parameters()
        if custom is None:
            return defaults
        return ModelParameters(
            temperature=custom.temperature if custom.temperature is not None else defaults.temperature,
            max_tokens=custom.max_tokens or defaults.max_tokens,
            max_duration=custom.max_duration or defaults.max_duration,
            fps=custom.fps if custom.fps != defaults.fps else defaults.fps,
            width=custom.width or defaults.width,
            height=custom.height or defaults.height,
            guidance_scale=custom.guidance_scale or defaults.guidance_scale,
            num_inference_steps=custom.num_inference_steps or defaults.num_inference_steps,
            motion_bucket_id=custom.motion_bucket_id or defaults.motion_bucket_id,
            sampling_method=custom.sampling_method if custom.sampling_method != defaults.sampling_method else defaults.sampling_method,
            seed=custom.seed,
            model_version=custom.model_version or defaults.model_version,
        )
