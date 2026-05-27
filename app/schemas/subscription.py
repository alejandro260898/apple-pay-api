"""
Schemas comunes para la API
"""
from pydantic import BaseModel
from datetime import datetime


class HealthCheckResponse(BaseModel):
    """Response para endpoints de salud"""
    status: str
    timestamp: datetime
    version: str

