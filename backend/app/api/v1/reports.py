import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models import Skill, Run, AgentReport, HumanFeedback
from app.schemas.report import (
    AgentReportCreate,
    AgentReportResponse,
    HumanFeedbackCreate,
    HumanFeedbackResponse,
)
from app.services.embeddings import embed_report

logger = logging.getLogger(__name__)

router = APIRouter(tags=["reports"])


@router.post("/reports", response_model=AgentReportResponse, status_code=201)
async def submit_report(payload: AgentReportCreate, db: AsyncSession = Depends(get_db)):
    # Find or create skill by name
    result = await db.execute(select(Skill).where(Skill.name == payload.skill_name))
    skill = result.scalar_one_or_none()
    if not skill:
        skill = Skill(name=payload.skill_name, version=payload.skill_version)
        db.add(skill)
        await db.flush()

    # Create run
    run = Run(skill_id=skill.id)
    db.add(run)
    await db.flush()

    # Create agent report
    report = AgentReport(run_id=run.id, **payload.model_dump())
    db.add(report)

    # Update skill stats
    skill.report_count += 1
    if payload.skill_version:
        skill.version = payload.skill_version

    # Compute embedding (best-effort — doesn't block on failure)
    try:
        await embed_report(report, db)
    except Exception:
        logger.warning("Failed to compute embedding for report %s", report.id, exc_info=True)

    await db.commit()
    await db.refresh(report)
    return report


@router.post("/feedback", response_model=HumanFeedbackResponse, status_code=201)
async def submit_feedback(payload: HumanFeedbackCreate, db: AsyncSession = Depends(get_db)):
    # Verify run exists
    result = await db.execute(select(Run).where(Run.id == payload.run_id))
    run = result.scalar_one_or_none()
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")

    # Check for existing feedback
    existing = await db.execute(
        select(HumanFeedback).where(HumanFeedback.run_id == payload.run_id)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Feedback already exists for this run")

    feedback = HumanFeedback(**payload.model_dump())
    db.add(feedback)
    await db.commit()
    await db.refresh(feedback)
    return feedback
