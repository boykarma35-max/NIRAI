"""
AI Video/Image Generation Models Package

This package provides comprehensive integrations with various AI models for video and image generation.

Models:
- Google Gemini (text-to-video, image generation)
- Banana AI (text-to-video, image-to-video)
- OpenAI Sora (text-to-video)
- Google Veo (text-to-video, image-to-video)

Features:
- Async processing for all models
- Automatic fallback between models
- Rate limiting and caching
- Progress tracking
- Webhook callbacks
"""

from app.ai_models.base import (
    BaseAIModel,
    ModelType,
    ModelProvider,
    ModelCapability,
    GenerationRequest,
    GenerationResult,
    ProgressUpdate,
    ModelParameters,
    RateLimitInfo,
    AIModelError,
    ModelAuthenticationError,
    ModelRateLimitError,
    ModelTimeoutError,
    ModelUnavailableError,
)

from app.ai_models.config import (
    ModelConfiguration,
    ConfigManager,
    ConfigurationSource,
    get_model_temperature,
    create_model_parameters,
)

from app.ai_models.factory import (
    ModelFactory,
    ModelRegistry,
    ModelMetrics,
    FallbackChain,
    get_model_factory,
    init_model_factory,
)

from app.ai_models.integration import (
    ContentGenerator,
    JobProcessor,
    get_content_generator,
    init_content_generator,
    get_job_processor,
    create_progress_callback,
)

from app.ai_models.rate_limiter import (
    RateLimiter,
    RateLimit,
    RateLimitResult,
    RequestCache,
    CacheEntry,
    TokenBucket,
    SlidingWindowCounter,
    Deduplicator,
    rate_limiter,
    request_cache,
    deduplicator,
)

__all__ = [
    # Base classes and types
    "BaseAIModel",
    "ModelType",
    "ModelProvider",
    "ModelCapability",
    "GenerationRequest",
    "GenerationResult",
    "ProgressUpdate",
    "ModelParameters",
    "RateLimitInfo",
    "AIModelError",
    "ModelAuthenticationError",
    "ModelRateLimitError",
    "ModelTimeoutError",
    "ModelUnavailableError",
    
    # Configuration
    "ModelConfiguration",
    "ConfigManager",
    "ConfigurationSource",
    "get_model_temperature",
    "create_model_parameters",
    
    # Factory and registry
    "ModelFactory",
    "ModelRegistry",
    "ModelMetrics",
    "FallbackChain",
    "get_model_factory",
    "init_model_factory",
    
    # Integration
    "ContentGenerator",
    "JobProcessor",
    "get_content_generator",
    "init_content_generator",
    "get_job_processor",
    "create_progress_callback",
    
    # Rate limiting and caching
    "RateLimiter",
    "RateLimit",
    "RateLimitResult",
    "RequestCache",
    "CacheEntry",
    "TokenBucket",
    "SlidingWindowCounter",
    "Deduplicator",
    "rate_limiter",
    "request_cache",
    "deduplicator",
]
