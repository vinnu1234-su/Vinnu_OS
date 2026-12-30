from services.platform_admin.models.health_model import HealthResponse


def get_health() -> HealthResponse:
    """Report this service's process status without touching SQL Server."""
    return HealthResponse(status="ok", service="Platform Admin API")
