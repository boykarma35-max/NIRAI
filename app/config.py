import logging
import os
from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application configuration settings."""
    
    # Environment
    environment: str = os.getenv("ENVIRONMENT", "development")
    debug: bool = os.getenv("DEBUG", "true").lower() == "true"
    
    # Logging
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    
    # API
    api_prefix: str = "/api"
    api_title: str = "NIRAI Video Generation API"
    api_description: str = "Backend API for video generation from images and text"
    api_version: str = "0.1.0"
    
    # File handling
    max_upload_size: int = int(os.getenv("MAX_UPLOAD_SIZE", 104857600))  # 100MB
    allowed_extensions: list[str] = [ext.strip() for ext in os.getenv("ALLOWED_EXTENSIONS", "jpg,jpeg,png,gif").split(",")]
    
    # CORS
    frontend_url: str = os.getenv("FRONTEND_URL", "http://localhost:3000")
    
    # Database
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./nirai.db")
    auto_create_db: bool = os.getenv("AUTO_CREATE_DB", "true").lower() == "true"

    # SQLAlchemy connection pooling (primarily for PostgreSQL)
    db_pool_size: int = int(os.getenv("DB_POOL_SIZE", "5"))
    db_max_overflow: int = int(os.getenv("DB_MAX_OVERFLOW", "10"))
    db_pool_timeout: int = int(os.getenv("DB_POOL_TIMEOUT", "30"))
    db_pool_recycle: int = int(os.getenv("DB_POOL_RECYCLE", "1800"))
    
    # Redis
    redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379")
    
    # Worker configuration
    max_workers: int = int(os.getenv("MAX_WORKERS", "4"))
    job_timeout: int = int(os.getenv("JOB_TIMEOUT", "3600"))  # 1 hour default
    max_retries: int = int(os.getenv("MAX_RETRIES", "3"))
    
    # Webhook configuration
    webhook_timeout: int = int(os.getenv("WEBHOOK_TIMEOUT", "30"))
    
    # AI Models Configuration
    # Google Gemini
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    gemini_timeout: int = int(os.getenv("GEMINI_TIMEOUT", "300"))
    
    # Banana AI
    banana_api_key: str = os.getenv("BANANA_API_KEY", "")
    banana_team_id: str = os.getenv("BANANA_TEAM_ID", "")
    banana_timeout: int = int(os.getenv("BANANA_TIMEOUT", "300"))
    
    # OpenAI Sora
    sora_api_key: str = os.getenv("SORA_API_KEY", "")
    sora_organization: str = os.getenv("SORA_ORGANIZATION", "")
    sora_timeout: int = int(os.getenv("SORA_TIMEOUT", "600"))
    use_local_sora: bool = os.getenv("USE_LOCAL_SORA", "false").lower() == "true"
    local_sora_url: str = os.getenv("LOCAL_SORA_URL", "http://localhost:8000")
    
    # Google Veo
    veo_api_key: str = os.getenv("VEO_API_KEY", "")
    veo_timeout: int = int(os.getenv("VEO_TIMEOUT", "600"))
    veo_model_version: str = os.getenv("VEO_MODEL_VERSION", "veo-2")
    use_local_veo: bool = os.getenv("USE_LOCAL_VEO", "false").lower() == "true"
    local_veo_url: str = os.getenv("LOCAL_VEO_URL", "http://localhost:8001")
    
    # Rate Limiting
    rate_limit_enabled: bool = os.getenv("RATE_LIMIT_ENABLED", "true").lower() == "true"
    rate_limit_requests_per_minute: int = int(os.getenv("RATE_LIMIT_REQUESTS", "50"))
    
    # Caching
    cache_enabled: bool = os.getenv("CACHE_ENABLED", "true").lower() == "true"
    cache_ttl: int = int(os.getenv("CACHE_TTL", "3600"))  # 1 hour default
    
    # Model Settings (High temperature for creative outputs)
    default_temperature: float = float(os.getenv("DEFAULT_TEMPERATURE", "0.8"))
    video_max_duration: int = int(os.getenv("VIDEO_MAX_DURATION", "60"))
    image_default_width: int = int(os.getenv("IMAGE_DEFAULT_WIDTH", "1024"))
    image_default_height: int = int(os.getenv("IMAGE_DEFAULT_HEIGHT", "1024"))
    
    # Directories
    base_dir: Path = Path(__file__).parent.parent
    uploads_dir: Path = base_dir / "uploads"
    videos_dir: Path = base_dir / "videos"
    temp_dir: Path = base_dir / "temp"
    logs_dir: Path = base_dir / "logs"
    
    class Config:
        env_file = ".env"
        case_sensitive = False
    
    def create_directories(self) -> None:
        """Create necessary directories if they don't exist."""
        directories = [
            self.uploads_dir,
            self.videos_dir,
            self.temp_dir,
            self.logs_dir,
            self.base_dir / "logs" / "celery"
        ]
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)


def get_logger(name: str) -> logging.Logger:
    """Get a configured logger instance."""
    logger = logging.getLogger(name)
    
    # Only configure if not already configured
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        logger.setLevel(os.getenv("LOG_LEVEL", "INFO"))
    
    return logger


settings = Settings()
settings.create_directories()
