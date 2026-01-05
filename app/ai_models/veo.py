"""
Google Veo Model Integration

Video generation using Google's Veo model or compatible open-source alternatives.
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
class VeoAPIConfig:
    """Veo API configuration."""
    api_key: Optional[str] = None
    base_url: str = "https://generativelanguage.googleapis.com/v1beta"
    timeout: float = 600.0  # 10 minutes for video generation
    max_retries: int = 3
    verify_ssl: bool = True
    model_version: str = "veo-2"  # Use latest Veo version
    use_local_model: bool = False  # Use local/open-source alternative
    local_model_url: Optional[str] = None  # Local model endpoint


class VeoModel(BaseAIModel):
    """Google Veo model integration for video generation.
    
    Supports:
    - Text-to-video generation
    - Image-to-video generation with motion control
    - Compatible with open-source alternatives (AnimateDiff, ModelScope)
    """
    
    def __init__(self, config: Optional[VeoAPIConfig] = None):
        self.config = config or VeoAPIConfig()
        self._client: Optional[httpx.AsyncClient] = None
        self._rate_limit_info: Optional[RateLimitInfo] = None
        self._model_versions = {
            ModelType.TEXT_TO_VIDEO: f"{self.config.model_version}",
            ModelType.IMAGE_TO_VIDEO: f"{self.config.model_version}-image",
        }
    
    @property
    def provider_name(self) -> str:
        return "google-veo" if not self.config.use_local_model else "veo-local"
    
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
        """Initialize the Veo API client."""
        try:
            if not self.config.api_key:
                self.config.api_key = os.getenv("VEO_API_KEY")
            
            if not self.config.api_key and not self.config.use_local_model:
                logger.warning("Veo API key not configured")
                return False
            
            headers = {"Content-Type": "application/json"}
            if self.config.api_key:
                headers["x-goog-api-key"] = self.config.api_key
            
            self._client = httpx.AsyncClient(
                timeout=self.config.timeout,
                verify=self.config.verify_ssl,
                headers=headers
            )
            
            logger.info(f"Veo model initialized (local: {self.config.use_local_model}, version: {self.config.model_version})")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize Veo model: {e}")
            return False
    
    async def validate_connection(self) -> bool:
        """Validate Veo API connection."""
        if not self._client:
            await self.initialize()
        
        if not self._client:
            return False
        
        try:
            if self.config.use_local_model:
                response = await self._client.get(self.config.local_model_url or "http://localhost:8001/health")
            else:
                response = await self._client.get(
                    f"{self.config.base_url}/models",
                    params={"key": self.config.api_key}
                )
            return response.status_code == 200
            
        except Exception as e:
            logger.error(f"Veo connection validation failed: {e}")
            return False
    
    async def generate(
        self,
        request: GenerationRequest,
        progress_callback: Optional[callable] = None
    ) -> GenerationResult:
        """Generate content using Veo."""
        start_time = time.time()
        
        try:
            if not self._client:
                if not await self.initialize():
                    raise ModelUnavailableError(
                        "Veo model not initialized",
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
            logger.error(f"Veo generation error: {e}", exc_info=True)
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
        """Generate text-to-video using Veo API."""
        if progress_callback:
            progress_callback(ProgressUpdate(10, "preparing", "Preparing video generation request"))
        
        model_version = self._model_versions.get(
            ModelType.TEXT_TO_VIDEO,
            self.config.model_version
        )
        
        params = request.parameters or ModelParameters()
        duration = request.duration or params.max_duration or 5
        
        prompt = self._build_video_prompt(request.prompt, request.style)
        
        if self.config.use_local_model:
            return await self._generate_local(
                request, prompt, duration, start_time, progress_callback
            )
        
        payload = {
            "model": model_version,
            "prompt": prompt,
            "config": {
                "duration_seconds": duration,
                "fps": request.fps or params.fps or 24,
                "aspect_ratio": self._get_aspect_ratio(params),
                "temperature": params.temperature or 0.9,  # High temperature for creativity
                "motion_bucket_id": params.motion_bucket_id,
            }
        }
        
        if progress_callback:
            progress_callback(ProgressUpdate(25, "submitting", "Submitting to Veo API"))
        
        response = await self._make_request(
            "POST",
            f"{self.config.base_url}/{model_version}:generateVideo",
            json=payload
        )
        
        if progress_callback:
            progress_callback(ProgressUpdate(50, "processing", "Video generation in progress"))
        
        # Handle async response
        operation_name = response.get("operation", {}).get("name")
        if operation_name:
            result = await self._wait_for_completion(operation_name, progress_callback)
        else:
            result = response
        
        processing_time = time.time() - start_time
        
        if result.get("done"):
            video_data = result.get("response", {}).get("result", {}).get("video", {})
            return GenerationResult(
                success=True,
                result_id=video_data.get("id", f"veo-{request.request_id}"),
                output_url=video_data.get("uri"),
                duration=float(duration),
                width=video_data.get("width"),
                height=video_data.get("height"),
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
                error_message=result.get("error", {}).get("message", "Video generation failed"),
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
        """Generate image-to-video using Veo API."""
        if progress_callback:
            progress_callback(ProgressUpdate(10, "preparing", "Preparing image-to-video request"))
        
        model_version = self._model_versions.get(
            ModelType.IMAGE_TO_VIDEO,
            f"{self.config.model_version}-image"
        )
        
        params = request.parameters or ModelParameters()
        duration = request.duration or params.max_duration or 5
        
        if self.config.use_local_model:
            payload = {
                "image": request.input_image_url or self._encode_image(request.input_image_path),
                "prompt": request.prompt or "Add subtle natural motion",
                "duration": duration,
                "fps": request.fps or params.fps or 24,
                "motion_bucket_id": int(request.motion_intensity * 255),
                "temperature": params.temperature or 0.9,
            }
        else:
            payload = {
                "model": model_version,
                "input_image": request.input_image_url or self._encode_image(request.input_image_path),
                "prompt": request.prompt or "Add subtle natural motion",
                "config": {
                    "duration_seconds": duration,
                    "fps": request.fps or params.fps or 24,
                    "motion_bucket_id": int(request.motion_intensity * 255),
                    "temperature": params.temperature or 0.9,
                }
            }
        
        if progress_callback:
            progress_callback(ProgressUpdate(25, "submitting", "Submitting to Veo API"))
        
        response = await self._make_request(
            "POST",
            f"{self.config.base_url}/{model_version}:generateVideo",
            json=payload
        )
        
        if progress_callback:
            progress_callback(ProgressUpdate(50, "processing", "Converting image to video"))
        
        operation_name = response.get("operation", {}).get("name")
        if operation_name:
            result = await self._wait_for_completion(operation_name, progress_callback)
        else:
            result = response
        
        processing_time = time.time() - start_time
        
        if result.get("done"):
            video_data = result.get("response", {}).get("result", {}).get("video", {})
            return GenerationResult(
                success=True,
                result_id=video_data.get("id", f"veo-i2v-{request.request_id}"),
                output_url=video_data.get("uri"),
                duration=float(duration),
                width=video_data.get("width"),
                height=video_data.get("height"),
                metadata={
                    "model_version": model_version,
                    "motion_intensity": request.motion_intensity,
                },
                processing_time=processing_time,
                model_used=self.provider_name,
                generated_at=datetime.utcnow(),
            )
        else:
            return GenerationResult(
                success=False,
                error_message=result.get("error", {}).get("message", "Image-to-video conversion failed"),
                error_details=result,
                processing_time=processing_time,
                model_used=self.provider_name,
            )
    
    async def _generate_local(
        self,
        request: GenerationRequest,
        prompt: str,
        duration: int,
        start_time: float,
        progress_callback: Optional[callable]
    ) -> GenerationResult:
        """Generate using local/open-source compatible API."""
        if progress_callback:
            progress_callback(ProgressUpdate(25, "submitting", "Submitting to local model"))
        
        params = request.parameters or ModelParameters()
        
        payload = {
            "prompt": prompt if request.model_type == ModelType.TEXT_TO_VIDEO else None,
            "image": request.input_image_url or self._encode_image(request.input_image_path),
            "num_frames": duration * (request.fps or params.fps or 24),
            "width": params.width or 1280,
            "height": params.height or 720,
            "motion_bucket_id": int(request.motion_intensity * 255) if request.model_type == ModelType.IMAGE_TO_VIDEO else 127,
            "temperature": params.temperature or 0.9,
            "guidance_scale": params.guidance_scale or 7.5,
            "num_inference_steps": params.num_inference_steps or 25,
            "seed": params.seed if params.seed else -1,
        }
        
        base_url = self.config.local_model_url or "http://localhost:8001"
        response = await self._make_request(
            "POST",
            f"{base_url}/generate",
            json=payload
        )
        
        if progress_callback:
            progress_callback(ProgressUpdate(50, "processing", "Video generation in progress"))
        
        processing_time = time.time() - start_time
        
        if response.get("status") == "success":
            return GenerationResult(
                success=True,
                result_id=response.get("video_id", f"veo-local-{request.request_id}"),
                output_url=response.get("output_url"),
                output_path=response.get("output_path"),
                duration=float(duration),
                metadata={
                    "model_version": self.config.model_version,
                    "motion_bucket_id": payload.get("motion_bucket_id"),
                },
                processing_time=processing_time,
                model_used=self.provider_name,
                generated_at=datetime.utcnow(),
            )
        else:
            return GenerationResult(
                success=False,
                error_message=response.get("error", "Video generation failed"),
                error_details=response,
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
        """Get aspect ratio string from parameters."""
        if params.width and params.height:
            ratio = params.width / params.height
            if ratio > 1.7:
                return "16:9"
            elif ratio < 0.6:
                return "9:16"
            return "1:1"
        return "16:9"
    
    async def _make_request(
        self,
        method: str,
        url: str,
        **kwargs
    ) -> Dict[str, Any]:
        """Make HTTP request to Veo API with retry logic."""
        try:
            response = await self._client.request(
                method, url, **kwargs
            )
            
            self._update_rate_limit_info(response.headers)
            
            if response.status_code == 401:
                raise ModelAuthenticationError(
                    "Invalid API key for Veo",
                    self.provider_name
                )
            
            if response.status_code == 429:
                raise ModelRateLimitError(
                    "Rate limit exceeded for Veo API",
                    self.provider_name,
                    self._rate_limit_info
                )
            
            if response.status_code == 503:
                raise ModelUnavailableError(
                    "Veo service temporarily unavailable",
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
        max_wait: float = 600.0
    ) -> Dict[str, Any]:
        """Wait for async operation to complete."""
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
    
    def _update_rate_limit_info(self, headers: Dict[str, str]) -> None:
        """Update rate limit information from response headers."""
        self._rate_limit_info = RateLimitInfo(
            remaining=int(headers.get("x-ratelimit-remaining", 0)),
            limit=int(headers.get("x-ratelimit-limit", 0)),
            reset_at=None,
        )
    
    async def cancel_generation(self, request_id: str) -> bool:
        """Cancel an ongoing generation."""
        logger.info(f"Cancellation requested for {request_id}, but not supported by Veo")
        return False
    
    def get_rate_limit_status(self) -> Optional[RateLimitInfo]:
        """Get current rate limit status."""
        return self._rate_limit_info
    
    async def health_check(self) -> bool:
        """Check Veo service health."""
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


# Convenience function for creating Veo model
def create_veo_model(api_key: Optional[str] = None, use_local: bool = False) -> VeoModel:
    """Create and initialize a Veo model instance."""
    config = VeoAPIConfig(api_key=api_key, use_local_model=use_local)
    return VeoModel(config)
