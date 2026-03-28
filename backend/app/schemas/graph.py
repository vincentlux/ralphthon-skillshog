import uuid

from pydantic import BaseModel


class GraphNode(BaseModel):
    id: str
    type: str  # skill, theme, framework, failure_mode, suggested_fix
    label: str
    data: dict = {}


class GraphEdge(BaseModel):
    source: str
    target: str
    type: str  # mentions, similar_to, fails_on, works_well_for, suggests_fix_for


class KnowledgeGraph(BaseModel):
    nodes: list[GraphNode]
    edges: list[GraphEdge]


class ThemeResponse(BaseModel):
    id: uuid.UUID
    label: str
    summary: str | None
    report_count: int
    sentiment: float

    model_config = {"from_attributes": True}


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    answer: str
    sources: list[dict] = []
