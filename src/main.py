"""Main application entry point"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from src.config import settings
from src.infrastructure import (
    configure_logging,
    configure_tracing,
    instrument_fastapi,
    message_queue,
    get_logger
)


# Configure logging and tracing
configure_logging()
configure_tracing()

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    # Startup
    logger.info(
        "application_starting",
        app_name=settings.app_name,
        version=settings.app_version,
        environment=settings.environment
    )
    
    # Initialize message queue connection
    try:
        await message_queue.connect()
        logger.info("message_queue_initialized")
    except Exception as e:
        logger.error("message_queue_initialization_failed", error=str(e))
        raise
    
    # Initialize connections here in future tasks
    # - Database connections
    # - Storage clients
    
    yield
    
    # Shutdown
    logger.info("application_shutting_down")
    
    # Close message queue connection
    try:
        await message_queue.disconnect()
        logger.info("message_queue_disconnected")
    except Exception as e:
        logger.error("message_queue_disconnect_failed", error=str(e))
    
    # Close connections here in future tasks


def create_app() -> FastAPI:
    """Create and configure FastAPI application"""
    
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        debug=settings.debug,
        lifespan=lifespan,
    )
    
    # Instrument FastAPI with OpenTelemetry
    instrument_fastapi(app)
    
    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Health check endpoint
    @app.get("/health")
    async def health_check():
        """Health check endpoint"""
        return {
            "status": "healthy",
            "app": settings.app_name,
            "version": settings.app_version,
            "environment": settings.environment,
            "message_queue_connected": message_queue.is_connected
        }
    
    # Include API routes
    from src.api import property_routes, document_routes, progress_routes, performance_routes
    app.include_router(property_routes.router, prefix=settings.api_prefix)
    app.include_router(document_routes.router, prefix=settings.api_prefix)
    app.include_router(progress_routes.router, prefix=settings.api_prefix)
    app.include_router(performance_routes.router, prefix=settings.api_prefix)
    
    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "src.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
    )
