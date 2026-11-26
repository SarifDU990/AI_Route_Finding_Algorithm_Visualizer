from fastapi import APIRouter
from datetime import datetime, timezone
import sys
import platform

from app.config import settings
from app.models.schemas import HealthCheckResponse

router = APIRouter(tags=["Health"])

@router.get("/health", response_model=HealthCheckResponse)
def health_check():
    """Health check endpoint to verify backend status, version, and platform info."""
    return HealthCheckResponse(
        status="healthy",
        app_name=settings.PROJECT_NAME,
        version=settings.VERSION,
        timestamp=datetime.now(timezone.utc).isoformat(),
        active_area=settings.DEFAULT_AREA,
        environment={
            "python_version": sys.version.split(" ")[0],
            "os": platform.system(),
            "os_release": platform.release(),
            "architecture": platform.machine()
        }
    )

