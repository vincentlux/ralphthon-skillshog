import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class AgentReportCreate(BaseModel):
    skill_name: str = Field(..., max_length=255)
    skill_version: str | None = None
    task_attempted: str
    success: bool
    confidence: int = Field(..., ge=1, le=10)
    what_was_useful: str | None = None
    what_was_confusing: str | None = None
    what_was_missing: str | None = None
    suggested_improvement: str | None = None
    framework: str | None = None
    language: str | None = None
    repo_context: str | None = None
    agent_id: str | None = None


class AgentReportResponse(BaseModel):
    id: uuid.UUID
    run_id: uuid.UUID
    skill_name: str
    skill_version: str | None
    task_attempted: str
    success: bool
    confidence: int
    what_was_useful: str | None
    what_was_confusing: str | None
    what_was_missing: str | None
    suggested_improvement: str | None
    framework: str | None
    language: str | None
    repo_context: str | None
    agent_id: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class HumanFeedbackCreate(BaseModel):
    run_id: uuid.UUID
    was_helpful: str = Field(..., pattern="^(yes|no|partial)$")
    what_felt_unclear: str | None = None
    what_should_change: str | None = None


class HumanFeedbackResponse(BaseModel):
    id: uuid.UUID
    run_id: uuid.UUID
    was_helpful: str
    what_felt_unclear: str | None
    what_should_change: str | None
    created_at: datetime

    model_config = {"from_attributes": True}
