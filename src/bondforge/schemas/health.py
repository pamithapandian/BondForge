from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str = Field(description="Service health status", examples=["ok"])
    app_name: str = Field(description="Configured application name")
