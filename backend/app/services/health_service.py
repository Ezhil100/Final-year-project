"""Business-logic layer placeholder for the health endpoint.
Services contain business logic only — no HTTP, no SQL. Instances are
created by api/deps.py factories and injected, never used as singletons."""

from dataclasses import dataclass


@dataclass(frozen=True)
class HealthStatus:
    status: str
    service: str


class HealthService:
    def get_health_status(self, service_name: str) -> HealthStatus:
        return HealthStatus(status="ok", service=service_name)
