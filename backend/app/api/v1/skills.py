import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func as sa_func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.session import get_db
from app.models import Skill, Run, AgentReport, Theme
from app.schemas.skill import SkillCreate, SkillSummary, SkillDetail
from app.schemas.report import AgentReportResponse
from app.schemas.graph import ThemeResponse, KnowledgeGraph, ChatRequest, ChatResponse
from app.services.graph_builder import build_skill_graph
from app.services.chat import answer_skill_question
from app.services.clustering import cluster_skill_reports
from app.services.health import compute_health_score

router = APIRouter(prefix="/skills", tags=["skills"])


@router.get("", response_model=list[SkillSummary])
async def list_skills(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Skill).order_by(Skill.report_count.desc()))
    return result.scalars().all()


@router.post("", response_model=SkillDetail, status_code=201)
async def create_skill(payload: SkillCreate, db: AsyncSession = Depends(get_db)):
    existing = await db.execute(select(Skill).where(Skill.name == payload.name))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail=f"Skill '{payload.name}' already exists")
    skill = Skill(**payload.model_dump())
    db.add(skill)
    await db.commit()
    await db.refresh(skill)
    return skill


@router.get("/{skill_id}", response_model=SkillDetail)
async def get_skill(skill_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Skill).where(Skill.id == skill_id))
    skill = result.scalar_one_or_none()
    if not skill:
        raise HTTPException(status_code=404, detail="Skill not found")
    return skill


@router.get("/{skill_id}/reports", response_model=list[AgentReportResponse])
async def get_skill_reports(skill_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(AgentReport)
        .join(Run)
        .where(Run.skill_id == skill_id)
        .order_by(AgentReport.created_at.desc())
    )
    return result.scalars().all()


@router.get("/{skill_id}/themes", response_model=list[ThemeResponse])
async def get_skill_themes(skill_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Theme)
        .where(Theme.skill_id == skill_id)
        .order_by(Theme.report_count.desc())
    )
    return result.scalars().all()


@router.get("/{skill_id}/graph", response_model=KnowledgeGraph)
async def get_skill_graph(skill_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Skill).where(Skill.id == skill_id))
    skill = result.scalar_one_or_none()
    if not skill:
        raise HTTPException(status_code=404, detail="Skill not found")
    return await build_skill_graph(skill_id, db)


@router.post("/{skill_id}/chat", response_model=ChatResponse)
async def chat_about_skill(
    skill_id: uuid.UUID,
    request: ChatRequest,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Skill).where(Skill.id == skill_id))
    skill = result.scalar_one_or_none()
    if not skill:
        raise HTTPException(status_code=404, detail="Skill not found")
    return await answer_skill_question(skill_id, request.message, db)


@router.post("/{skill_id}/cluster", response_model=list[ThemeResponse])
async def cluster_skill(skill_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    """Run semantic clustering on a skill's reports to generate themes."""
    result = await db.execute(select(Skill).where(Skill.id == skill_id))
    skill = result.scalar_one_or_none()
    if not skill:
        raise HTTPException(status_code=404, detail="Skill not found")
    themes = await cluster_skill_reports(skill_id, db)
    # Recompute health score after clustering (top_issue may change)
    await compute_health_score(skill_id, db)
    await db.commit()
    return themes


@router.post("/{skill_id}/health", response_model=dict)
async def recompute_health(skill_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    """Recompute health score for a skill from its report data."""
    result = await db.execute(select(Skill).where(Skill.id == skill_id))
    skill = result.scalar_one_or_none()
    if not skill:
        raise HTTPException(status_code=404, detail="Skill not found")
    scores = await compute_health_score(skill_id, db)
    await db.commit()
    return scores
