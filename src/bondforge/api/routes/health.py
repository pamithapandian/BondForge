from fastapi import APIRouter

from bondforge.core.config import settings
from bondforge.schemas.health import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse, summary="Check service health")
def get_health() -> HealthResponse:
    return HealthResponse(status="ok", app_name=settings.app_name)
