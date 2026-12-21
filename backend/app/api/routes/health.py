"""Health route: thin HTTP handler — call the service, map via the
transformer, return the DTO. No business logic or I/O here."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import get_health_service
from app.config import get_settings
from app.dto.common import ErrorResponse
from app.dto.health import HealthResponse
from app.services.health_service import HealthService
from app.transformers.health_transformer import to_health_response

router = APIRouter(tags=["health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    operation_id="getHealth",
    responses={500: {"model": ErrorResponse}},
)
def get_health(
    service: Annotated[HealthService, Depends(get_health_service)],
) -> HealthResponse:
    status = service.get_health_status(get_settings().app_name)
    return to_health_response(status)
