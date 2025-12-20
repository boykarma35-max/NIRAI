"""Entry point for the NIRAI Video Generation API."""

from app.main import app

if __name__ == "__main__":
    import uvicorn
    from app.config import settings, get_logger
    
    logger = get_logger(__name__)
    
    logger.info(f"Starting NIRAI API Server in {settings.environment} mode")
    logger.info(f"Debug mode: {settings.debug}")
    logger.info(f"Frontend URL: {settings.frontend_url}")
    
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )
