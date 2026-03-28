import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class SkillCreate(BaseModel):
    name: str = Field(..., max_length=255)
    description: str | None = None
    source_url: str | None = None
    version: str | None = None


class SkillSummary(BaseModel):
    id: uuid.UUID
    name: str
    description: str | None
    health_score: float
    report_count: int
    top_issue: str | None
    trend: str
    recent_activity: list[int] = []
    created_at: datetime

    model_config = {"from_attributes": True}


class SkillDetail(SkillSummary):
    source_url: str | None
    version: str | None
    updated_at: datetime
