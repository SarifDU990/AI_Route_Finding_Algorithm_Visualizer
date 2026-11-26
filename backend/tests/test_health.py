from app.main import root
from app.api.routes_health import health_check
from app.config import settings

def test_root_endpoint():
    data = root()
    assert "message" in data
    assert "docs_url" in data
    assert data["health_check"] == f"{settings.API_V1_STR}/health"

def test_health_check_endpoint():
    data = health_check()
    assert data.status == "healthy"
    assert data.app_name == settings.PROJECT_NAME
    assert data.version == settings.VERSION
    assert data.active_area == settings.DEFAULT_AREA
    assert "python_version" in data.environment
