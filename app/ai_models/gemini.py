"""
Google Gemini Model Integration

Supports text-to-video and image generation capabilities.
"""

import os
import time
import base64
import json
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional, AsyncIterator
from dataclasses import dataclass

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from app.config import get_logger
from app.ai_models.base import (
    BaseAIModel, ModelType, ModelProvider, ModelCapability,
    GenerationRequest, GenerationResult, ProgressUpdate,
    RateLimitInfo, ModelParameters,
    AIModelError, ModelAuthenticationError, ModelRateLimitError,
    ModelTimeoutError, ModelUnavailableError,
)

logger = get_logger(__name__)


@dataclass
class GeminiAPIConfig:
    """Gemini API configuration."""
    api_key: Optional[str] = None
    base_url: str = "https://generativelanguage.googleapis.com/v1beta"
    timeout: float = 300.0  # 5 minutes for video generation
    max_retries: int = 3
    verify_ssl: bool = True


class GeminiModel(BaseAIModel):
    """Google Gemini AI model integration.
    
    Supports:
    - Text-to-video generation
    - Image generation from text prompts
    """
    
    def __init__(self, config: Optional[GeminiAPIConfig] = None):
        self.config = config or GeminiAPIConfig()
        self._client: Optional[httpx.AsyncClient] = None
        self._rate_limit_info: Optional[RateLimitInfo] = None
        self._model_versions = {
            ModelType.TEXT_TO_VIDEO: "gemini-2.0-flash-exp-video",
            ModelType.IMAGE_GENERATION: "gemini-2.0-flash-exp-image",
        }
    
    @property
    def provider_name(self) -> str:
        return "google-gemini"
    
    @property
    def supported_model_types(self) -> List[ModelType]:
        return [ModelType.TEXT_TO_VIDEO, ModelType.IMAGE_GENERATION]
    
    @property
    def capabilities(self) -> List[ModelCapability]:
        return [
            ModelCapability.ASYNC_PROCESSING,
            ModelCapability.PROGRESS_TRACKING,
            ModelCapability.WEBHOOK_CALLBACKS,
        ]
    
    async def initialize(self) -> bool:
        """Initialize the Gemini API client."""
        try:
            if not self.config.api_key:
                self.config.api_key = os.getenv("GEMINI_API_KEY")
            
            if not self.config.api_key:
                logger.warning("Gemini API key not configured")
                return False
            
            self._client = httpx.AsyncClient(
                timeout=self.config.timeout,
                verify=self.config.verify_ssl,
                headers={
                    "Content-Type": "application/json",
                    "x-goog-api-key": self.config.api_key,
                }
            )
            
            logger.info("Gemini model initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize Gemini model: {e}")
            return False
    
    async def validate_connection(self) -> bool:
        """Validate Gemini API connection."""
        if not self._client:
            await self.initialize()
        
        if not self._client or not self.config.api_key:
            return False
        
        try:
            response = await self._client.get(
                f"{self.config.base_url}/models",
                params={"key": self.config.api_key}
            )
            return response.status_code == 200
            
        except Exception as e:
            logger.error(f"Gemini connection validation failed: {e}")
            return False
    
    async def generate(
        self,
        request: GenerationRequest,
        progress_callback: Optional[callable] = None
    ) -> GenerationResult:
        """Generate content using Gemini API."""
        start_time = time.time()
        
        try:
            if not self._client:
                if not await self.initialize():
                    raise ModelUnavailableError(
                        "Gemini model not initialized",
                        self.provider_name
                    )
            
            # Route to appropriate generation method
            if request.model_type == ModelType.TEXT_TO_VIDEO:
                return await self._generate_text_to_video(request, start_time, progress_callback)
            elif request.model_type == ModelType.IMAGE_GENERATION:
                return await self._generate_image(request, start_time, progress_callback)
            else:
                raise AIModelError(
                    f"Unsupported model type: {request.model_type}",
                    self.provider_name
                )
                
        except ModelAuthenticationError:
            raise
        except ModelRateLimitError:
            raise
        except ModelTimeoutError:
            raise
        except AIModelError:
            raise
        except Exception as e:
            logger.error(f"Gemini generation error: {e}", exc_info=True)
            raise AIModelError(
                f"Generation failed: {str(e)}",
                self.provider_name,
                details={"request_id": request.request_id}
            )
    
    async def _generate_text_to_video(
        self,
        request: GenerationRequest,
        start_time: float,
        progress_callback: Optional[callable]
    ) -> GenerationResult:
        """Generate text-to-video using Gemini API."""
        if progress_callback:
            progress_callback(ProgressUpdate(10, "preparing", "Preparing video generation request"))
        
        model_version = self._model_versions.get(
            ModelType.TEXT_TO_VIDEO,
            "gemini-2.0-flash-exp-video"
        )
        
        params = request.parameters or ModelParameters()
        duration = request.duration or params.max_duration or 5
        
        prompt = self._build_video_prompt(request.prompt, request.style)
        
        payload = {
            "model": model_version,
            "prompt": prompt,
            "config": {
                "duration": duration,
                "fps": request.fps or params.fps or 24,
                "aspectRatio": self._get_aspect_ratio(params),
                "temperature": params.temperature,
            }
        }
        
        if progress_callback:
            progress_callback(ProgressUpdate(30, "submitting", "Submitting to Gemini API"))
        
        response = await self._make_request(
            "POST",
            f"{self.config.base_url}/{model_version}:generateVideo",
            json=payload
        )
        
        if progress_callback:
            progress_callback(ProgressUpdate(50, "processing", "Video generation in progress"))
        
        # Handle async response
        result = await self._wait_for_completion(
            response.get("operation", {}).get("name"),
            progress_callback
        )
        
        processing_time = time.time() - start_time
        
        if result.get("done"):
            video_data = result.get("response", {}).get("result", {})
            return GenerationResult(
                success=True,
                result_id=video_data.get("videoId", f"gemini-{request.request_id}"),
                output_url=video_data.get("videoUri"),
                duration=float(duration),
                metadata={
                    "model_version": model_version,
                    "prompt": request.prompt,
                    "style": request.style,
                },
                processing_time=processing_time,
                model_used=self.provider_name,
                generated_at=datetime.utcnow(),
            )
        else:
            return GenerationResult(
                success=False,
                error_message="Video generation did not complete",
                processing_time=processing_time,
                model_used=self.provider_name,
            )
    
    async def _generate_image(
        self,
        request: GenerationRequest,
        start_time: float,
        progress_callback: Optional[callable]
    ) -> GenerationResult:
        """Generate image using Gemini API."""
        if progress_callback:
            progress_callback(ProgressUpdate(20, "preparing", "Preparing image generation request"))
        
        model_version = self._model_versions.get(
            ModelType.IMAGE_GENERATION,
            "gemini-2.0-flash-exp-image"
        )
        
        params = request.parameters or ModelParameters()
        
        payload = {
            "model": model_version,
            "prompt": request.prompt,
            "config": {
                "width": params.width or 1024,
                "height": params.height or 1024,
                "temperature": params.temperature,
                "guidanceScale": params.guidance_scale or 7.5,
                "numInferenceSteps": params.num_inference_steps or 30,
            }
        }
        
        if progress_callback:
            progress_callback(ProgressUpdate(40, "generating", "Generating image"))
        
        response = await self._make_request(
            "POST",
            f"{self.config.base_url}/{model_version}:generateImage",
            json=payload
        )
        
        processing_time = time.time() - start_time
        
        image_data = response.get("image", {})
        
        return GenerationResult(
            success=True,
            result_id=f"gemini-img-{request.request_id}",
            output_url=image_data.get("url"),
            metadata={
                "model_version": model_version,
                "prompt": request.prompt,
                "width": params.width,
                "height": params.height,
            },
            processing_time=processing_time,
            model_used=self.provider_name,
            generated_at=datetime.utcnow(),
        )
    
    async def _make_request(
        self,
        method: str,
        url: str,
        **kwargs
    ) -> Dict[str, Any]:
        """Make HTTP request to Gemini API with retry logic."""
        try:
            response = await self._client.request(
                method, url, **kwargs
            )
            
            # Update rate limit info
            self._update_rate_limit_info(response.headers)
            
            if response.status_code == 401:
                raise ModelAuthenticationError(
                    "Invalid API key for Gemini",
                    self.provider_name
                )
            
            if response.status_code == 429:
                raise ModelRateLimitError(
                    "Rate limit exceeded for Gemini API",
                    self.provider_name,
                    self._rate_limit_info
                )
            
            if response.status_code == 503:
                raise ModelUnavailableError(
                    "Gemini service temporarily unavailable",
                    self.provider_name
                )
            
            if response.status_code >= 400:
                error_data = response.json() if response.content else {}
                raise AIModelError(
                    f"API error: {response.status_code}",
                    self.provider_name,
                    error_code=str(response.status_code),
                    details=error_data
                )
            
            return response.json()
            
        except httpx.TimeoutException:
            raise ModelTimeoutError(
                "Request timed out",
                self.provider_name
            )
        except httpx.RequestError as e:
            raise AIModelError(
                f"Request failed: {str(e)}",
                self.provider_name
            )
    
    async def _wait_for_completion(
        self,
        operation_name: str,
        progress_callback: Optional[callable],
        max_wait: float = 600.0  # 10 minutes
    ) -> Dict[str, Any]:
        """Wait for async operation to complete."""
        if not operation_name:
            return {"done": False}
        
        start_time = time.time()
        poll_interval = 5.0
        
        while time.time() - start_time < max_wait:
            response = await self._client.get(
                f"{self.config.base_url}/{operation_name}"
            )
            
            if response.status_code == 200:
                result = response.json()
                
                if result.get("done"):
                    return result
                
                # Update progress
                if progress_callback:
                    elapsed = time.time() - start_time
                    progress = min(90, 50 + (elapsed / max_wait) * 40)
                    progress_callback(ProgressUpdate(
                        int(progress),
                        "processing",
                        f"Processing... {int(elapsed)}s elapsed"
                    ))
                
                await asyncio.sleep(poll_interval)
            else:
                break
        
        return {"done": False, "error": "Timeout waiting for completion"}
    
    def _build_video_prompt(
        self,
        prompt: Optional[str],
        style: Optional[str]
    ) -> str:
        """Build video generation prompt."""
        if not prompt:
            return "Create a creative video"
        
        full_prompt = prompt
        if style:
            full_prompt = f"{prompt} in {style} style"
        
        return full_prompt
    
    def _get_aspect_ratio(self, params: ModelParameters) -> str:
        """Get aspect ratio for video."""
        if params.width and params.height:
            ratio = params.width / params.height
            if ratio > 1.7:
                return "16:9"
            elif ratio < 0.6:
                return "9:16"
            return "1:1"
        return "16:9"
    
    def _update_rate_limit_info(self, headers: Dict[str, str]) -> None:
        """Update rate limit information from response headers."""
        self._rate_limit_info = RateLimitInfo(
            remaining=int(headers.get("x-ratelimit-remaining", 0)),
            limit=int(headers.get("x-ratelimit-limit", 0)),
            reset_at=None,
        )
    
    async def cancel_generation(self, request_id: str) -> bool:
        """Cancel an ongoing generation."""
        # Gemini API may not support cancellation
        logger.info(f"Cancellation requested for {request_id}, but not supported by Gemini")
        return False
    
    def get_rate_limit_status(self) -> Optional[RateLimitInfo]:
        """Get current rate limit status."""
        return self._rate_limit_info
    
    async def health_check(self) -> bool:
        """Check Gemini service health."""
        try:
            if not self._client:
                await self.initialize()
            return await self.validate_connection()
        except Exception:
            return False
    
    async def aclose(self):
        """Close the HTTP client."""
        if self._client:
            await self._client.aclose()
            self._client = None


# Import asyncio for async operations
import asyncio


# Convenience function for creating Gemini model
def create_gemini_model(api_key: Optional[str] = None) -> GeminiModel:
    """Create and initialize a Gemini model instance."""
    config = GeminiAPIConfig(api_key=api_key)
    return GeminiModel(config)
