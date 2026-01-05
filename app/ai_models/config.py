"""
Model Configuration Management

This module handles configuration loading, validation, and database storage
for AI model parameters.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
import json
import logging

from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from app.config import get_logger
from app.database import ModelConfig as DBModelConfig

logger = get_logger(__name__)


class ConfigurationSource(str, Enum):
    """Source of configuration."""
    DATABASE = "database"
    ENVIRONMENT = "environment"
    DEFAULT = "default"


@dataclass
class ModelConfiguration:
    """Model configuration container."""
    model_name: str
    provider: str
    temperature: float = 0.8
    parameters: Dict[str, Any] = field(default_factory=dict)
    enabled: bool = True
    priority: int = 0  # Lower = higher priority
    max_requests_per_minute: Optional[int] = None
    max_requests_per_day: Optional[int] = None
    fallback_to: Optional[str] = None  # Fallback model name
    source: ConfigurationSource = ConfigurationSource.DEFAULT
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "model_name": self.model_name,
            "provider": self.provider,
            "temperature": self.temperature,
            "parameters": self.parameters,
            "enabled": self.enabled,
            "priority": self.priority,
            "max_requests_per_minute": self.max_requests_per_minute,
            "max_requests_per_day": self.max_requests_per_day,
            "fallback_to": self.fallback_to,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ModelConfiguration":
        return cls(
            model_name=data.get("model_name", "unknown"),
            provider=data.get("provider", "unknown"),
            temperature=data.get("temperature", 0.8),
            parameters=data.get("parameters", {}),
            enabled=data.get("enabled", True),
            priority=data.get("priority", 0),
            max_requests_per_minute=data.get("max_requests_per_minute"),
            max_requests_per_day=data.get("max_requests_per_day"),
            fallback_to=data.get("fallback_to"),
            source=data.get("source", ConfigurationSource.DEFAULT),
        )


class ConfigManager:
    """Manager for model configurations."""
    
    # Default configurations for all supported models
    DEFAULT_CONFIGS: Dict[str, Dict[str, Any]] = {
        "gemini": {
            "model_name": "gemini",
            "provider": "google",
            "temperature": 0.8,
            "parameters": {
                "model_version": "gemini-pro-video",
                "max_duration": 60,
                "aspect_ratios": ["16:9", "9:16", "1:1"],
                "supported_features": ["text_to_video", "image_generation"],
            },
            "priority": 1,
            "max_requests_per_minute": 30,
            "max_requests_per_day": 1000,
            "fallback_to": "veo",
        },
        "banana": {
            "model_name": "banana",
            "provider": "banana",
            "temperature": 0.85,
            "parameters": {
                "model_version": "banana-scaled",
                "max_duration": 60,
                "fps_options": [24, 30, 60],
                "supported_features": ["text_to_video", "image_to_video"],
            },
            "priority": 2,
            "max_requests_per_minute": 60,
            "max_requests_per_day": 2000,
            "fallback_to": "sora",
        },
        "sora": {
            "model_name": "sora",
            "provider": "openai",
            "temperature": 0.75,
            "parameters": {
                "model_version": "sora-turbo",
                "max_duration": 60,
                "fps": 24,
                "resolutions": ["720p", "1080p", "4k"],
                "supported_features": ["text_to_video"],
            },
            "priority": 3,
            "max_requests_per_minute": 20,
            "max_requests_per_day": 500,
            "fallback_to": "veo",
        },
        "veo": {
            "model_name": "veo",
            "provider": "google",
            "temperature": 0.9,
            "parameters": {
                "model_version": "veo-2",
                "max_duration": 60,
                "motion_bucket_id_range": [1, 255],
                "supported_features": ["text_to_video", "image_to_video"],
            },
            "priority": 4,
            "max_requests_per_minute": 25,
            "max_requests_per_day": 800,
            "fallback_to": "banana",
        },
        "stable_video_diffusion": {
            "model_name": "stable_video_diffusion",
            "provider": "stability_ai",
            "temperature": 0.8,
            "parameters": {
                "model_version": "svd-xt",
                "max_duration": 4,
                "fps": 24,
                "motion_bucket_id": 127,
                "supported_features": ["image_to_video"],
            },
            "priority": 5,
            "max_requests_per_minute": 10,
            "max_requests_per_day": 200,
            "fallback_to": "banana",
        },
        "stable_diffusion": {
            "model_name": "stable_diffusion",
            "provider": "stability_ai",
            "temperature": 0.85,
            "parameters": {
                "model_version": "sd-xl",
                "width": 1024,
                "height": 1024,
                "guidance_scale": 7.5,
                "num_inference_steps": 30,
                "supported_features": ["image_generation"],
            },
            "priority": 5,
            "max_requests_per_minute": 15,
            "max_requests_per_day": 400,
            "fallback_to": "gemini",
        },
    }
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_config(self, model_name: str) -> ModelConfiguration:
        """Get configuration for a specific model."""
        # First try database
        db_config = self._load_from_database(model_name)
        if db_config:
            return db_config
        
        # Fall back to default configs
        if model_name in self.DEFAULT_CONFIGS:
            return ModelConfiguration.from_dict(self.DEFAULT_CONFIGS[model_name])
        
        # Return a default configuration
        return ModelConfiguration(
            model_name=model_name,
            provider="unknown",
            temperature=0.8,
            source=ConfigurationSource.DEFAULT,
        )
    
    def _load_from_database(self, model_name: str) -> Optional[ModelConfiguration]:
        """Load configuration from database."""
        try:
            db_config = self.db.query(DBModelConfig).filter(
                DBModelConfig.model_name == model_name
            ).first()
            
            if db_config:
                return ModelConfiguration(
                    model_name=db_config.model_name,
                    provider=db_config.model_name.split("_")[0] if "_" in db_config.model_name else "unknown",
                    temperature=db_config.temperature,
                    parameters=db_config.parameters or {},
                    source=ConfigurationSource.DATABASE,
                    created_at=db_config.created_at,
                    updated_at=db_config.updated_at,
                )
        except SQLAlchemyError as e:
            logger.error(f"Database error loading config for {model_name}: {e}")
        
        return None
    
    def save_config(self, config: ModelConfiguration) -> ModelConfiguration:
        """Save or update configuration in database."""
        try:
            db_config = self.db.query(DBModelConfig).filter(
                DBModelConfig.model_name == config.model_name
            ).first()
            
            if db_config:
                db_config.temperature = config.temperature
                db_config.parameters = config.parameters
                db_config.updated_at = datetime.utcnow()
            else:
                db_config = DBModelConfig(
                    model_name=config.model_name,
                    temperature=config.temperature,
                    parameters=config.parameters,
                )
                self.db.add(db_config)
            
            self.db.commit()
            self.db.refresh(db_config)
            
            logger.info(f"Saved configuration for model: {config.model_name}")
            return config
            
        except SQLAlchemyError as e:
            self.db.rollback()
            logger.error(f"Database error saving config for {config.model_name}: {e}")
            raise
    
    def get_all_configs(self) -> List[ModelConfiguration]:
        """Get all model configurations."""
        configs = []
        
        # Add database configs
        try:
            db_configs = self.db.query(DBModelConfig).all()
            for db_config in db_configs:
                configs.append(ModelConfiguration(
                    model_name=db_config.model_name,
                    provider=db_config.model_name.split("_")[0],
                    temperature=db_config.temperature,
                    parameters=db_config.parameters or {},
                    source=ConfigurationSource.DATABASE,
                    created_at=db_config.created_at,
                    updated_at=db_config.updated_at,
                ))
        except SQLAlchemyError as e:
            logger.error(f"Database error loading all configs: {e}")
        
        # Add default configs not in database
        for model_name, config_data in self.DEFAULT_CONFIGS.items():
            if not any(c.model_name == model_name for c in configs):
                configs.append(ModelConfiguration.from_dict(config_data))
        
        return configs
    
    def get_best_model_for_task(
        self, 
        task_type: str,
        available_models: Optional[List[str]] = None
    ) -> Optional[str]:
        """Get the best model for a specific task type.
        
        Args:
            task_type: Type of task (text_to_video, image_to_video, image_generation)
            available_models: List of available model names (uses all if None)
            
        Returns:
            Best model name or None
        """
        candidates = []
        
        for model_name, config_data in self.DEFAULT_CONFIGS.items():
            if available_models and model_name not in available_models:
                continue
            
            supported = config_data.get("parameters", {}).get("supported_features", [])
            if task_type in supported:
                candidates.append((model_name, config_data))
        
        # Sort by priority (lower number = higher priority)
        candidates.sort(key=lambda x: x[1].get("priority", 999))
        
        if candidates:
            return candidates[0][0]
        
        return None
    
    def initialize_default_configs(self) -> None:
        """Initialize default configurations in database."""
        for model_name, config_data in self.DEFAULT_CONFIGS.items():
            try:
                existing = self.db.query(DBModelConfig).filter(
                    DBModelConfig.model_name == model_name
                ).first()
                
                if not existing:
                    db_config = DBModelConfig(
                        model_name=model_name,
                        temperature=config_data["temperature"],
                        parameters=config_data,
                    )
                    self.db.add(db_config)
                    logger.info(f"Created default config for: {model_name}")
                
            except SQLAlchemyError as e:
                self.db.rollback()
                logger.error(f"Error initializing config for {model_name}: {e}")
        
        self.db.commit()


def get_model_temperature(config: ModelConfiguration, task_type: str) -> float:
    """Get temperature setting for a specific task type.
    
    High temperature (0.7-0.9) for creative outputs.
    """
    # Check for task-specific temperature override
    task_temps = config.parameters.get("temperature_overrides", {}).get(task_type)
    if task_temps and "creative" in config.parameters.get("preset", ""):
        return task_temps.get("creative", config.temperature)
    
    return config.temperature


def create_model_parameters(
    config: ModelConfiguration,
    custom_params: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Create full parameters dict for API call."""
    params = {
        "temperature": config.temperature,
        **config.parameters,
    }
    
    if custom_params:
        params.update(custom_params)
    
    # Ensure high temperature for creative outputs
    if params.get("temperature", 0) < 0.7:
        params["temperature"] = 0.7
    
    return params
