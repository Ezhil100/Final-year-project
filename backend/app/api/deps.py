"""FastAPI dependency assembly point.

Routes depend on the factories here; this module is the only place that
knows how services are constructed from sessions, settings, and adapters.
"""

from app.database.session import get_db
from app.services.health_service import HealthService

__all__ = ["get_db", "get_health_service"]


def get_health_service() -> HealthService:
    return HealthService()
