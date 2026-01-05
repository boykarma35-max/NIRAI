"""
Sora (OpenAI) Model Integration

Text-to-video generation using OpenAI Sora or compatible open-source alternatives.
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
class SoraAPIConfig:
    """Sora API configuration."""
    api_key: Optional[str] = None
    organization: Optional[str] = None
    base_url: str = "https://api.openai.com/v1"
    timeout: float = 600.0  # 10 minutes for video generation
    max_retries: int = 3
    verify_ssl: bool = True
    use_local_model: bool = False  # Use local/open-source alternative
    local_model_url: Optional[str] = None  # Local model endpoint


class SoraModel(BaseAIModel):
    """OpenAI Sora model integration for text-to-video generation.
    
    Also supports compatible open-source alternatives via local deployment.
    
    Supports:
    - Text-to-video generation (Sora primary)
    - Compatible with open-source alternatives (ModelScope, AnimateDiff)
    """
    
    def __init__(self, config: Optional[SoraAPIConfig] = None):
        self.config = config or SoraAPIConfig()
        self._client: Optional[httpx.AsyncClient] = None
        self._rate_limit_info: Optional[RateLimitInfo] = None
        self._model_id = "sora-turbo" if not self.config.use_local_model else "sora-compatible"
    
    @property
    def provider_name(self) -> str:
        return "openai-sora" if not self.config.use_local_model else "sora-local"
    
    @property
    def supported_model_types(self) -> List[ModelType]:
        return [ModelType.TEXT_TO_VIDEO]
    
    @property
    def capabilities(self) -> List[ModelCapability]:
        return [
            ModelCapability.ASYNC_PROCESSING,
            ModelCapability.PROGRESS_TRACKING,
            ModelCapability.WEBHOOK_CALLBACKS,
        ]
    
    async def initialize(self) -> bool:
        """Initialize the Sora API client."""
        try:
            if not self.config.api_key:
                self.config.api_key = os.getenv("SORA_API_KEY")
            
            if not self.config.api_key and not self.config.use_local_model:
                logger.warning("Sora API key not configured")
                return False
            
            headers = {"Content-Type": "application/json"}
            if self.config.api_key:
                headers["Authorization"] = f"Bearer {self.config.api_key}"
            if self.config.organization:
                headers["OpenAI-Organization"] = self.config.organization
            
            self._client = httpx.AsyncClient(
                timeout=self.config.timeout,
                verify=self.config.verify_ssl,
                headers=headers
            )
            
            logger.info(f"Sora model initialized (local: {self.config.use_local_model})")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize Sora model: {e}")
            return False
    
    async def validate_connection(self) -> bool:
        """Validate Sora API connection."""
        if not self._client:
            await self.initialize()
        
        if not self._client:
            return False
        
        try:
            if self.config.use_local_model:
                response = await self._client.get(self.config.local_model_url or "http://localhost:8000/health")
            else:
                response = await self._client.get(
                    f"{self.config.base_url}/models"
                )
            return response.status_code == 200
            
        except Exception as e:
            logger.error(f"Sora connection validation failed: {e}")
            return False
    
    async def generate(
        self,
        request: GenerationRequest,
        progress_callback: Optional[callable] = None
    ) -> GenerationResult:
        """Generate text-to-video using Sora."""
        start_time = time.time()
        
        try:
            if not self._client:
                if not await self.initialize():
                    raise ModelUnavailableError(
                        "Sora model not initialized",
                        self.provider_name
                    )
            
            if request.model_type != ModelType.TEXT_TO_VIDEO:
                raise AIModelError(
                    f"Sora only supports text-to-video, got: {request.model_type}",
                    self.provider_name
                )
            
            return await self._generate_text_to_video(request, start_time, progress_callback)
                
        except ModelAuthenticationError:
            raise
        except ModelRateLimitError:
            raise
        except ModelTimeoutError:
            raise
        except AIModelError:
            raise
        except Exception as e:
            logger.error(f"Sora generation error: {e}", exc_info=True)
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
        """Generate text-to-video using Sora API."""
        if progress_callback:
            progress_callback(ProgressUpdate(10, "preparing", "Preparing video generation request"))
        
        params = request.parameters or ModelParameters()
        duration = request.duration or params.max_duration or 5
        resolution = self._get_resolution(params)
        
        # Build the prompt
        prompt = self._build_video_prompt(request.prompt, request.style)
        
        if self.config.use_local_model:
            return await self._generate_local(request, prompt, duration, resolution, start_time, progress_callback)
        else:
            return await self._generate_openai(request, prompt, duration, resolution, start_time, progress_callback)
    
    async def _generate_openai(
        self,
        request: GenerationRequest,
        prompt: str,
        duration: int,
        resolution: str,
        start_time: float,
        progress_callback: Optional[callable]
    ) -> GenerationResult:
        """Generate using OpenAI Sora API."""
        if progress_callback:
            progress_callback(ProgressUpdate(25, "submitting", "Submitting to Sora API"))
        
        payload = {
            "model": self._model_id,
            "input": prompt,
            "duration": duration,
            "resolution": resolution,
            "temperature": params.temperature if (params := request.parameters) else 0.75,
        }
        
        response = await self._make_request(
            "POST",
            f"{self.config.base_url}/video/generations",
            json=payload
        )
        
        if progress_callback:
            progress_callback(ProgressUpdate(50, "processing", "Video generation in progress"))
        
        # Handle async response
        video_id = response.get("id")
        if video_id:
            result = await self._wait_for_completion(video_id, progress_callback)
        else:
            result = response
        
        processing_time = time.time() - start_time
        
        if result.get("status") == "completed":
            video_data = result.get("output", {})
            return GenerationResult(
                success=True,
                result_id=video_data.get("id", f"sora-{request.request_id}"),
                output_url=video_data.get("url"),
                duration=float(duration),
                metadata={
                    "model_id": self._model_id,
                    "prompt": request.prompt,
                    "resolution": resolution,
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
    
    async def _generate_local(
        self,
        request: GenerationRequest,
        prompt: str,
        duration: int,
        resolution: str,
        start_time: float,
        progress_callback: Optional[callable]
    ) -> GenerationResult:
        """Generate using local/open-source compatible API."""
        if progress_callback:
            progress_callback(ProgressUpdate(25, "submitting", "Submitting to local model"))
        
        payload = {
            "prompt": prompt,
            "num_frames": duration * 24,  # 24fps default
            "width": params.width if (params := request.parameters) and params.width else 1280,
            "height": params.height if params and params.height else 720,
            "temperature": params.temperature if params else 0.75,
            "guidance_scale": params.guidance_scale if params else 7.5,
            "num_inference_steps": params.num_inference_steps if params else 25,
            "seed": params.seed if params and params.seed else -1,
        }
        
        base_url = self.config.local_model_url or "http://localhost:8000"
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
                result_id=response.get("video_id", f"sora-local-{request.request_id}"),
                output_url=response.get("output_url"),
                output_path=response.get("output_path"),
                duration=float(duration),
                metadata={
                    "model_id": self._model_id,
                    "prompt": request.prompt,
                    "resolution": resolution,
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
    
    def _get_resolution(self, params: ModelParameters) -> str:
        """Get resolution string from parameters."""
        width = params.width or 1280
        height = params.height or 720
        
        if width >= 3840 and height >= 2160:
            return "4k"
        elif width >= 1920 and height >= 1080:
            return "1080p"
        elif width >= 1280 and height >= 720:
            return "720p"
        return "720p"
    
    async def _make_request(
        self,
        method: str,
        url: str,
        **kwargs
    ) -> Dict[str, Any]:
        """Make HTTP request to Sora API with retry logic."""
        try:
            response = await self._client.request(
                method, url, **kwargs
            )
            
            self._update_rate_limit_info(response.headers)
            
            if response.status_code == 401:
                raise ModelAuthenticationError(
                    "Invalid API key for Sora",
                    self.provider_name
                )
            
            if response.status_code == 429:
                raise ModelRateLimitError(
                    "Rate limit exceeded for Sora API",
                    self.provider_name,
                    self._rate_limit_info
                )
            
            if response.status_code == 503:
                raise ModelUnavailableError(
                    "Sora service temporarily unavailable",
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
        video_id: str,
        progress_callback: Optional[callable],
        max_wait: float = 600.0
    ) -> Dict[str, Any]:
        """Wait for video generation to complete."""
        start_time = time.time()
        poll_interval = 5.0
        
        while time.time() - start_time < max_wait:
            response = await self._client.get(
                f"{self.config.base_url}/videos/{video_id}"
            )
            
            if response.status_code == 200:
                result = response.json()
                status = result.get("status")
                
                if status in ["completed", "failed", "error"]:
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
        
        return {"status": "timeout", "error": "Generation timed out"}
    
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
                f"{self.config.base_url}/videos/{request_id}"
            )
            return response.status_code in [200, 204]
        except Exception as e:
            logger.error(f"Failed to cancel Sora generation: {e}")
            return False
    
    def get_rate_limit_status(self) -> Optional[RateLimitInfo]:
        """Get current rate limit status."""
        return self._rate_limit_info
    
    async def health_check(self) -> bool:
        """Check Sora service health."""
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


# Convenience function for creating Sora model
def create_sora_model(api_key: Optional[str] = None, use_local: bool = False) -> SoraModel:
    """Create and initialize a Sora model instance."""
    config = SoraAPIConfig(api_key=api_key, use_local_model=use_local)
    return SoraModel(config)
