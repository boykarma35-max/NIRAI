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
        for directory in [self.uploads_dir, self.videos_dir, self.temp_dir, self.logs_dir]:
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
