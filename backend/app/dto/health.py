"""API contract model for the health endpoint. FastAPI generates the
OpenAPI document from these Pydantic models + routes; this model is the
source of truth (no hand-written OpenAPI files)."""

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    service: str
