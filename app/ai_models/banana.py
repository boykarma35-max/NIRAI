"""
Banana AI Model Integration

Scalable model hosting for video generation with high-throughput capabilities.
"""

import os
import time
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
class BananaAPIConfig:
    """Banana API configuration."""
    api_key: Optional[str] = None
    team_id: Optional[str] = None
    base_url: str = "https://api.banana.dev"
    timeout: float = 300.0
    max_retries: int = 3
    verify_ssl: bool = True


class BananaModel(BaseAIModel):
    """Banana AI model integration for scalable video generation.
    
    Supports:
    - Text-to-video generation
    - Image-to-video generation with motion control
    - High-throughput processing with GPU acceleration
    """
    
    def __init__(self, config: Optional[BananaAPIConfig] = None):
        self.config = config or BananaAPIConfig()
        self._client: Optional[httpx.AsyncClient] = None
        self._rate_limit_info: Optional[RateLimitInfo] = None
        self._model_versions = {
            ModelType.TEXT_TO_VIDEO: "banana-video-v1",
            ModelType.IMAGE_TO_VIDEO: "banana-img2vid-v1",
        }
        self._request_cache: Dict[str, Any] = {}
    
    @property
    def provider_name(self) -> str:
        return "banana-ai"
    
    @property
    def supported_model_types(self) -> List[ModelType]:
        return [ModelType.TEXT_TO_VIDEO, ModelType.IMAGE_TO_VIDEO]
    
    @property
    def capabilities(self) -> List[ModelCapability]:
        return [
            ModelCapability.ASYNC_PROCESSING,
            ModelCapability.BATCH_PROCESSING,
            ModelCapability.PROGRESS_TRACKING,
            ModelCapability.WEBHOOK_CALLBACKS,
        ]
    
    async def initialize(self) -> bool:
        """Initialize the Banana API client."""
        try:
            if not self.config.api_key:
                self.config.api_key = os.getenv("BANANA_API_KEY")
            
            if not self.config.team_id:
                self.config.team_id = os.getenv("BANANA_TEAM_ID")
            
            if not self.config.api_key:
                logger.warning("Banana API key not configured")
                return False
            
            self._client = httpx.AsyncClient(
                timeout=self.config.timeout,
                verify=self.config.verify_ssl,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {self.config.api_key}",
                }
            )
            
            logger.info("Banana model initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize Banana model: {e}")
            return False
    
    async def validate_connection(self) -> bool:
        """Validate Banana API connection."""
        if not self._client:
            await self.initialize()
        
        if not self._client or not self.config.api_key:
            return False
        
        try:
            response = await self._client.get(
                f"{self.config.base_url}/v1/models",
                headers={"Authorization": f"Bearer {self.config.api_key}"}
            )
            return response.status_code == 200
            
        except Exception as e:
            logger.error(f"Banana connection validation failed: {e}")
            return False
    
    async def generate(
        self,
        request: GenerationRequest,
        progress_callback: Optional[callable] = None
    ) -> GenerationResult:
        """Generate content using Banana API."""
        start_time = time.time()
        
        try:
            if not self._client:
                if not await self.initialize():
                    raise ModelUnavailableError(
                        "Banana model not initialized",
                        self.provider_name
                    )
            
            # Route to appropriate generation method
            if request.model_type == ModelType.TEXT_TO_VIDEO:
                return await self._generate_text_to_video(request, start_time, progress_callback)
            elif request.model_type == ModelType.IMAGE_TO_VIDEO:
                return await self._generate_image_to_video(request, start_time, progress_callback)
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
            logger.error(f"Banana generation error: {e}", exc_info=True)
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
        """Generate text-to-video using Banana API."""
        if progress_callback:
            progress_callback(ProgressUpdate(10, "preparing", "Preparing video generation request"))
        
        model_key = ModelType.TEXT_TO_VIDEO
        model_version = self._model_versions.get(model_key, "banana-video-v1")
        
        params = request.parameters or ModelParameters()
        duration = request.duration or params.max_duration or 5
        
        payload = {
            "model": model_version,
            "prompt": request.prompt or "Create a creative video",
            "duration": duration,
            "fps": request.fps or params.fps or 24,
            "temperature": params.temperature or 0.85,
            "width": params.width or 1280,
            "height": params.height or 720,
            "guidance_scale": params.guidance_scale or 7.5,
            "num_inference_steps": params.num_inference_steps or 25,
            "webhook_url": request.webhook_url,
            "webhook_secret": request.webhook_secret,
        }
        
        if progress_callback:
            progress_callback(ProgressUpdate(25, "submitting", "Submitting to Banana API"))
        
        response = await self._make_request(
            "POST",
            f"{self.config.base_url}/v1/generate",
            json=payload
        )
        
        if progress_callback:
            progress_callback(ProgressUpdate(50, "processing", "Video generation in progress"))
        
        # Handle long-running operation
        call_id = response.get("callID")
        if call_id:
            result = await self._wait_for_completion(call_id, progress_callback)
        else:
            result = response
        
        processing_time = time.time() - start_time
        
        if result.get("outputs"):
            video_data = result["outputs"][0] if isinstance(result["outputs"], list) else result["outputs"]
            return GenerationResult(
                success=True,
                result_id=video_data.get("id", f"banana-{request.request_id}"),
                output_url=video_data.get("url") or video_data.get("video_url"),
                output_path=video_data.get("local_path"),
                duration=float(video_data.get("duration", duration)),
                width=video_data.get("width"),
                height=video_data.get("height"),
                metadata={
                    "model_version": model_version,
                    "prompt": request.prompt,
                    "call_id": call_id,
                },
                processing_time=processing_time,
                model_used=self.provider_name,
                generated_at=datetime.utcnow(),
            )
        else:
            return GenerationResult(
                success=False,
                error_message=result.get("message", "Video generation failed"),
                error_details=result,
                processing_time=processing_time,
                model_used=self.provider_name,
            )
    
    async def _generate_image_to_video(
        self,
        request: GenerationRequest,
        start_time: float,
        progress_callback: Optional[callable]
    ) -> GenerationResult:
        """Generate image-to-video using Banana API."""
        if progress_callback:
            progress_callback(ProgressUpdate(10, "preparing", "Preparing image-to-video request"))
        
        model_key = ModelType.IMAGE_TO_VIDEO
        model_version = self._model_versions.get(model_key, "banana-img2vid-v1")
        
        params = request.parameters or ModelParameters()
        duration = request.duration or params.max_duration or 5
        
        payload = {
            "model": model_version,
            "input_image": request.input_image_url or self._encode_image(request.input_image_path),
            "prompt": request.prompt or "Add subtle motion",
            "duration": duration,
            "fps": request.fps or params.fps or 24,
            "motion_bucket_id": int(request.motion_intensity * 255),  # Scale to 0-255
            "temperature": params.temperature or 0.85,
            "webhook_url": request.webhook_url,
            "webhook_secret": request.webhook_secret,
        }
        
        if progress_callback:
            progress_callback(ProgressUpdate(25, "submitting", "Submitting to Banana API"))
        
        response = await self._make_request(
            "POST",
            f"{self.config.base_url}/v1/generate",
            json=payload
        )
        
        if progress_callback:
            progress_callback(ProgressUpdate(50, "processing", "Converting image to video"))
        
        call_id = response.get("callID")
        if call_id:
            result = await self._wait_for_completion(call_id, progress_callback)
        else:
            result = response
        
        processing_time = time.time() - start_time
        
        if result.get("outputs"):
            video_data = result["outputs"][0] if isinstance(result["outputs"], list) else result["outputs"]
            return GenerationResult(
                success=True,
                result_id=video_data.get("id", f"banana-i2v-{request.request_id}"),
                output_url=video_data.get("url") or video_data.get("video_url"),
                output_path=video_data.get("local_path"),
                duration=float(video_data.get("duration", duration)),
                width=video_data.get("width"),
                height=video_data.get("height"),
                metadata={
                    "model_version": model_version,
                    "motion_intensity": request.motion_intensity,
                    "call_id": call_id,
                },
                processing_time=processing_time,
                model_used=self.provider_name,
                generated_at=datetime.utcnow(),
            )
        else:
            return GenerationResult(
                success=False,
                error_message=result.get("message", "Image-to-video conversion failed"),
                error_details=result,
                processing_time=processing_time,
                model_used=self.provider_name,
            )
    
    def _encode_image(self, image_path: Optional[str]) -> Optional[str]:
        """Encode image to base64 for API upload."""
        if not image_path:
            return None
        
        try:
            with open(image_path, "rb") as f:
                import base64
                return base64.b64encode(f.read()).decode("utf-8")
        except Exception as e:
            logger.error(f"Failed to encode image: {e}")
            return None
    
    async def _make_request(
        self,
        method: str,
        url: str,
        **kwargs
    ) -> Dict[str, Any]:
        """Make HTTP request to Banana API with retry logic."""
        try:
            response = await self._client.request(
                method, url, **kwargs
            )
            
            self._update_rate_limit_info(response.headers)
            
            if response.status_code == 401:
                raise ModelAuthenticationError(
                    "Invalid API key for Banana",
                    self.provider_name
                )
            
            if response.status_code == 429:
                raise ModelRateLimitError(
                    "Rate limit exceeded for Banana API",
                    self.provider_name,
                    self._rate_limit_info
                )
            
            if response.status_code == 503:
                raise ModelUnavailableError(
                    "Banana service temporarily unavailable",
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
        call_id: str,
        progress_callback: Optional[callable],
        max_wait: float = 600.0
    ) -> Dict[str, Any]:
        """Wait for Banana generation to complete."""
        start_time = time.time()
        poll_interval = 3.0
        
        while time.time() - start_time < max_wait:
            response = await self._client.get(
                f"{self.config.base_url}/v1/get",
                params={"callID": call_id},
                headers={"Authorization": f"Bearer {self.config.api_key}"}
            )
            
            if response.status_code == 200:
                result = response.json()
                status = result.get("state")
                
                if status in ["completed", "failed"]:
                    return result
                
                # Update progress
                if progress_callback:
                    elapsed = time.time() - start_time
                    progress = min(90, 50 + (elapsed / max_wait) * 40)
                    progress_callback(ProgressUpdate(
                        int(progress),
                        status or "processing",
                        f"Processing... {int(elapsed)}s elapsed"
                    ))
                
                await asyncio.sleep(poll_interval)
            else:
                break
        
        return {"message": "Timeout waiting for completion", "state": "timeout"}
    
    def _update_rate_limit_info(self, headers: Dict[str, str]) -> None:
        """Update rate limit information from response headers."""
        self._rate_limit_info = RateLimitInfo(
            remaining=int(headers.get("x-ratelimit-remaining", 0)),
            limit=int(headers.get("x-ratelimit-limit", 0)),
            reset_at=None,
        )
    
    async def cancel_generation(self, request_id: str) -> bool:
        """Cancel an ongoing generation."""
        try:
            response = await self._client.delete(
                f"{self.config.base_url}/v1/cancel/{request_id}",
                headers={"Authorization": f"Bearer {self.config.api_key}"}
            )
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Failed to cancel Banana generation: {e}")
            return False
    
    def get_rate_limit_status(self) -> Optional[RateLimitInfo]:
        """Get current rate limit status."""
        return self._rate_limit_info
    
    async def health_check(self) -> bool:
        """Check Banana service health."""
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


# Convenience function for creating Banana model
def create_banana_model(api_key: Optional[str] = None) -> BananaModel:
    """Create and initialize a Banana model instance."""
    config = BananaAPIConfig(api_key=api_key)
    return BananaModel(config)
