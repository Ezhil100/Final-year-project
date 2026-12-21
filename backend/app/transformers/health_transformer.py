"""Transformer layer: domain result -> API DTO. Mapping only (§6.6)."""

from app.dto.health import HealthResponse
from app.services.health_service import HealthStatus


def to_health_response(status: HealthStatus) -> HealthResponse:
    return HealthResponse(status=status.status, service=status.service)
