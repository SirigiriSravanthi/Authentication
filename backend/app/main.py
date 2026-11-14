"""
FastAPI Main Application Entrypoint
Initializes ASGI app, configures CORS, mounts routers, registers exception handlers,
and configures logging.
"""

from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging

from app.config import get_settings
from app.core.logging import setup_logging
from app.core.exceptions import register_exception_handlers
from app.api.v1 import api_v1_router

settings = get_settings()
setup_logging(debug=settings.DEBUG)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle events: runs at application startup and shutdown."""
    logger.info(f"Starting {settings.APP_NAME} in [{settings.ENVIRONMENT}] mode...")
    yield
    logger.info(f"Shutting down {settings.APP_NAME}...")


def create_application() -> FastAPI:
    """Factory function to build and configure the FastAPI application."""
    app = FastAPI(
        title=settings.APP_NAME,
        version="1.0.0",
        description="Production-Ready Full-Stack Authentication API",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan
    )

    # 1. Configure CORS Middleware (Essential for cross-origin cookie credentials)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_origin_regex=settings.CORS_ORIGIN_REGEX,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 2. Register Global Centralized Exception Handlers
    register_exception_handlers(app)

    # 3. Mount Versioned API Routers
    app.include_router(api_v1_router, prefix=settings.API_V1_PREFIX)

    # 4. Root & Health Check Endpoints
    @app.get(
        "/health",
        tags=["System"],
        status_code=status.HTTP_200_OK,
        summary="Service Health Check"
    )
    async def health_check():
        return {
            "status": "healthy",
            "environment": settings.ENVIRONMENT,
            "app_name": settings.APP_NAME,
            "version": "1.0.0"
        }

    @app.get("/", tags=["System"], include_in_schema=False)
    async def root():
        return {
            "message": f"Welcome to {settings.APP_NAME} API. Visit /docs for interactive documentation."
        }

    return app


app = create_application()
