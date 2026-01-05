"""
Model Factory and Registry

This module provides intelligent model selection, load balancing, and fallback mechanisms.
"""

import os
import time
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from contextlib import asynccontextmanager
from collections import defaultdict

from app.config import get_logger
from app.ai_models.base import (
    BaseAIModel, ModelType, ModelCapability,
    GenerationRequest, GenerationResult, ProgressUpdate,
    ModelParameters,
    AIModelError, ModelAuthenticationError, ModelRateLimitError,
    ModelUnavailableError,
)
from app.ai_models.config import ConfigManager, ModelConfiguration, ConfigurationSource

logger = get_logger(__name__)


@dataclass
class ModelMetrics:
    """Metrics for model performance tracking."""
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    total_latency: float = 0.0
    last_used: Optional[datetime] = None
    consecutive_failures: int = 0
    rate_limit_hits: int = 0
    
    @property
    def success_rate(self) -> float:
        if self.total_requests == 0:
            return 0.0
        return self.successful_requests / self.total_requests
    
    @property
    def average_latency(self) -> float:
        if self.successful_requests == 0:
            return 0.0
        return self.total_latency / self.successful_requests


@dataclass
class FallbackChain:
    """Chain of models to try in order."""
    primary: str
    fallback_models: List[str] = field(default_factory=list)


class ModelRegistry:
    """Registry of available AI models."""
    
    def __init__(self):
        self._models: Dict[str, BaseAIModel] = {}
        self._configs: Dict[str, ModelConfiguration] = {}
        self._metrics: Dict[str, ModelMetrics] = defaultdict(ModelMetrics)
        self._initialized = False
    
    def register(self, model: BaseAIModel, config: Optional[ModelConfiguration] = None) -> None:
        """Register a model with the registry."""
        self._models[model.provider_name] = model
        if config:
            self._configs[model.provider_name] = config
        self._metrics[model.provider_name] = ModelMetrics()
        logger.info(f"Registered model: {model.provider_name}")
    
    def get(self, name: str) -> Optional[BaseAIModel]:
        """Get a model by name."""
        return self._models.get(name)
    
    def get_all(self) -> Dict[str, BaseAIModel]:
        """Get all registered models."""
        return self._models.copy()
    
    def get_metrics(self, name: str) -> ModelMetrics:
        """Get metrics for a model."""
        return self._metrics[name]
    
    def update_metrics(self, name: str, success: bool, latency: float) -> None:
        """Update metrics for a model."""
        metrics = self._metrics[name]
        metrics.total_requests += 1
        metrics.last_used = datetime.utcnow()
        
        if success:
            metrics.successful_requests += 1
            metrics.total_latency += latency
            metrics.consecutive_failures = 0
        else:
            metrics.failed_requests += 1
            metrics.consecutive_failures += 1
    
    def is_healthy(self, name: str) -> bool:
        """Check if a model is healthy (not failing consecutively)."""
        metrics = self._metrics[name]
        return metrics.consecutive_failures < 3
    
    def get_healthy_models(self) -> List[str]:
        """Get list of healthy model names."""
        return [name for name in self._models.keys() if self.is_healthy(name)]


class ModelFactory:
    """Factory for creating and managing AI models with intelligent selection."""
    
    # Default fallback chains for each task type
    FALLBACK_CHAINS: Dict[ModelType, FallbackChain] = {
        ModelType.TEXT_TO_VIDEO: FallbackChain(
            primary="gemini",
            fallback_models=["veo", "sora", "banana"]
        ),
        ModelType.IMAGE_TO_VIDEO: FallbackChain(
            primary="banana",
            fallback_models=["veo", "sora", "gemini"]
        ),
        ModelType.IMAGE_GENERATION: FallbackChain(
            primary="gemini",
            fallback_models=["stable_diffusion"]
        ),
    }
    
    def __init__(self, db_session=None):
        self.registry = ModelRegistry()
        self._db_session = db_session
        self._config_manager = ConfigManager(db_session) if db_session else None
        self._request_counts: Dict[str, List[datetime]] = defaultdict(list)
        self._cache: Dict[str, Tuple[GenerationResult, datetime]] = {}
        self._cache_ttl = 3600  # 1 hour cache
    
    async def initialize(self) -> bool:
        """Initialize all available models."""
        if self.registry._initialized:
            return True
        
        success = True
        
        # Initialize Gemini
        if await self._init_gemini():
            logger.info("Gemini model initialized")
        elif os.getenv("GEMINI_API_KEY"):
            logger.warning("Gemini model failed to initialize")
            success = False
        
        # Initialize Banana
        if await self._init_banana():
            logger.info("Banana model initialized")
        elif os.getenv("BANANA_API_KEY"):
            logger.warning("Banana model failed to initialize")
            success = False
        
        # Initialize Sora
        if await self._init_sora():
            logger.info("Sora model initialized")
        elif os.getenv("SORA_API_KEY") or os.getenv("USE_LOCAL_SORA", "").lower() == "true":
            logger.warning("Sora model failed to initialize")
            success = False
        
        # Initialize Veo
        if await self._init_veo():
            logger.info("Veo model initialized")
        elif os.getenv("VEO_API_KEY"):
            logger.warning("Veo model failed to initialize")
            success = False
        
        self.registry._initialized = success
        return success
    
    async def _init_gemini(self) -> bool:
        """Initialize Gemini model."""
        try:
            from app.ai_models.gemini import GeminiModel, GeminiAPIConfig
            
            api_key = os.getenv("GEMINI_API_KEY")
            if not api_key:
                return False
            
            config = GeminiAPIConfig(api_key=api_key)
            model = GeminiModel(config)
            
            if await model.initialize():
                self.registry.register(model)
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Failed to initialize Gemini: {e}")
            return False
    
    async def _init_banana(self) -> bool:
        """Initialize Banana model."""
        try:
            from app.ai_models.banana import BananaModel, BananaAPIConfig
            
            api_key = os.getenv("BANANA_API_KEY")
            if not api_key:
                return False
            
            config = BananaAPIConfig(api_key=api_key)
            model = BananaModel(config)
            
            if await model.initialize():
                self.registry.register(model)
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Failed to initialize Banana: {e}")
            return False
    
    async def _init_sora(self) -> bool:
        """Initialize Sora model."""
        try:
            from app.ai_models.sora import SoraModel, SoraAPIConfig
            
            api_key = os.getenv("SORA_API_KEY")
            use_local = os.getenv("USE_LOCAL_SORA", "").lower() == "true"
            
            if not api_key and not use_local:
                return False
            
            config = SoraAPIConfig(api_key=api_key, use_local_model=use_local)
            model = SoraModel(config)
            
            if await model.initialize():
                self.registry.register(model)
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Failed to initialize Sora: {e}")
            return False
    
    async def _init_veo(self) -> bool:
        """Initialize Veo model."""
        try:
            from app.ai_models.veo import VeoModel, VeoAPIConfig
            
            api_key = os.getenv("VEO_API_KEY")
            use_local = os.getenv("USE_LOCAL_VEO", "").lower() == "true"
            
            if not api_key and not use_local:
                return False
            
            config = VeoAPIConfig(api_key=api_key, use_local_model=use_local)
            model = VeoModel(config)
            
            if await model.initialize():
                self.registry.register(model)
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Failed to initialize Veo: {e}")
            return False
    
    def select_model(
        self,
        model_type: ModelType,
        preferred_model: Optional[str] = None,
        force: bool = False
    ) -> Optional[BaseAIModel]:
        """Intelligently select the best model for a task.
        
        Args:
            model_type: Type of generation task
            preferred_model: User's preferred model (if any)
            force: Force using preferred model even if unavailable
            
        Returns:
            Selected model or None if no suitable model found
        """
        # Check cache for request
        cache_key = f"{model_type.value}:{preferred_model or 'auto'}"
        if not force and cache_key in self._cache:
            cached_result, timestamp = self._cache[cache_key]
            if (datetime.utcnow() - timestamp).total_seconds() < self._cache_ttl:
                return cached_result
        
        # Get fallback chain
        chain = self.FALLBACK_CHAINS.get(model_type, FallbackChain(primary="gemini"))
        candidates = [chain.primary] + chain.fallback_models
        
        # Add preferred model if specified and valid
        if preferred_model:
            if preferred_model in candidates:
                candidates.remove(preferred_model)
            candidates.insert(0, preferred_model)
        
        # Select best available model
        selected = None
        for model_name in candidates:
            model = self.registry.get(model_name)
            if model and model.supports_model_type(model_type):
                if self.registry.is_healthy(model_name):
                    selected = model
                    break
        
        # Fall back to any available model if none healthy
        if not selected:
            for model_name in candidates:
                model = self.registry.get(model_name)
                if model and model.supports_model_type(model_type):
                    selected = model
                    break
        
        return selected
    
    async def generate(
        self,
        request: GenerationRequest,
        model_name: Optional[str] = None,
        use_fallback: bool = True,
        progress_callback: Optional[callable] = None
    ) -> GenerationResult:
        """Generate content with automatic model selection and fallback.
        
        Args:
            request: The generation request
            model_name: Specific model to use (optional)
            use_fallback: Whether to use fallback models on failure
            progress_callback: Optional progress callback
            
        Returns:
            GenerationResult from the successful model
        """
        # Check cache for duplicate requests
        request_hash = self._get_request_hash(request)
        if request_hash in self._cache:
            cached_result, timestamp = self._cache[request_hash]
            if (datetime.utcnow() - timestamp).total_seconds() < self._cache_ttl:
                logger.debug(f"Cache hit for request: {request_hash}")
                return cached_result
        
        # Ensure models are initialized
        if not self.registry._initialized:
            await self.initialize()
        
        # Get chain for model type
        chain = self.FALLBACK_CHAINS.get(request.model_type, FallbackChain(primary="gemini"))
        candidates = []
        
        if model_name:
            candidates = [model_name] + chain.fallback_models
        else:
            candidates = [chain.primary] + chain.fallback_models
        
        # Try each model in the chain
        last_error = None
        for candidate_name in candidates:
            model = self.registry.get(candidate_name)
            
            if not model:
                continue
            
            if not model.supports_model_type(request.model_type):
                continue
            
            # Check rate limits
            if self._is_rate_limited(candidate_name):
                logger.warning(f"Rate limited: {candidate_name}, trying next")
                continue
            
            try:
                # Apply model-specific parameters
                params = self._get_model_params(candidate_name, request.parameters)
                
                # Make request
                start_time = time.time()
                result = await model.generate(request, progress_callback)
                latency = time.time() - start_time
                
                # Update metrics
                self.registry.update_metrics(candidate_name, result.success, latency)
                
                if result.success:
                    # Cache successful result
                    self._cache[request_hash] = (result, datetime.utcnow())
                    return result
                
                last_error = result.error_message
                
            except ModelAuthenticationError as e:
                logger.error(f"Authentication error with {candidate_name}: {e}")
                self.registry.update_metrics(candidate_name, False, 0)
                # Don't try again with same credentials issue
                break
                
            except ModelRateLimitError as e:
                logger.warning(f"Rate limit with {candidate_name}: {e}")
                self.registry._metrics[candidate_name].rate_limit_hits += 1
                self._request_counts[candidate_name].append(datetime.utcnow())
                continue
                
            except ModelUnavailableError as e:
                logger.warning(f"Model unavailable: {candidate_name}, {e}")
                continue
                
            except Exception as e:
                logger.error(f"Error with {candidate_name}: {e}", exc_info=True)
                self.registry.update_metrics(candidate_name, False, 0)
                last_error = str(e)
                continue
        
        # All models failed
        if not use_fallback:
            raise AIModelError(
                f"All models failed. Last error: {last_error}",
                "model-factory"
            )
        
        return GenerationResult(
            success=False,
            error_message=f"All models failed. Last error: {last_error}",
            error_details={"tried_models": candidates}
        )
    
    def _get_request_hash(self, request: GenerationRequest) -> str:
        """Generate a hash for request caching."""
        import hashlib
        content = f"{request.model_type.value}:{request.prompt}:{request.input_image_path}"
        return hashlib.md5(content.encode()).hexdigest()
    
    def _is_rate_limited(self, model_name: str) -> bool:
        """Check if a model is rate limited."""
        # Get config for model
        if self._config_manager:
            config = self._config_manager.get_config(model_name)
            max_per_minute = config.max_requests_per_minute
        else:
            max_per_minute = 30  # Default limit
        
        # Clean old requests
        now = datetime.utcnow()
        self._request_counts[model_name] = [
            t for t in self._request_counts[model_name]
            if (now - t).total_seconds() < 60
        ]
        
        # Check limit
        return len(self._request_counts[model_name]) >= max_per_minute
    
    def _get_model_params(
        self,
        model_name: str,
        custom_params: Optional[ModelParameters] = None
    ) -> ModelParameters:
        """Get parameters for a specific model."""
        if self._config_manager:
            config = self._config_manager.get_config(model_name)
            params = custom_params or ModelParameters()
            return params._replace(temperature=config.temperature)
        
        return custom_params or ModelParameters()
    
    def get_model_status(self) -> Dict[str, Dict[str, Any]]:
        """Get status of all registered models."""
        status = {}
        
        for name, model in self.registry.get_all().items():
            metrics = self.registry.get_metrics(name)
            status[name] = {
                "healthy": self.registry.is_healthy(name),
                "supported_types": [mt.value for mt in model.supported_model_types],
                "capabilities": [c.value for c in model.capabilities],
                "metrics": {
                    "total_requests": metrics.total_requests,
                    "success_rate": metrics.success_rate,
                    "average_latency": metrics.average_latency,
                    "consecutive_failures": metrics.consecutive_failures,
                    "rate_limit_hits": metrics.rate_limit_hits,
                    "last_used": metrics.last_used.isoformat() if metrics.last_used else None,
                },
                "rate_limited": self._is_rate_limited(name),
            }
        
        return status
    
    def clear_cache(self) -> None:
        """Clear the request cache."""
        self._cache.clear()
    
    @asynccontextmanager
    async def get_session(self):
        """Context manager for model operations."""
        if not self.registry._initialized:
            await self.initialize()
        try:
            yield self
        finally:
            pass


# Global factory instance
_factory: Optional[ModelFactory] = None


def get_model_factory(db_session=None) -> ModelFactory:
    """Get or create the global model factory."""
    global _factory
    if _factory is None:
        _factory = ModelFactory(db_session)
    return _factory


async def init_model_factory(db_session=None) -> ModelFactory:
    """Initialize and return the model factory."""
    factory = get_model_factory(db_session)
    await factory.initialize()
    return factory
