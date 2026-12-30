from fastapi import APIRouter

from services.platform_admin.controllers.health_controller import get_health
from services.platform_admin.models.health_model import HealthResponse

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse)
def health_route() -> HealthResponse:
    return get_health()
