"""Skill health score computation.

Computes health_score, top_issue, and trend from report data.
Extracted from seed_db.py into a reusable service.
"""
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Skill, Run, AgentReport, Theme


async def compute_health_score(skill_id: uuid.UUID, db: AsyncSession) -> dict:
    """Recompute health score, top_issue, and trend for a skill.

    Health score formula: (success_rate * 60) + (avg_confidence/10 * 40)
    Range: 0.0 to 100.0

    Returns dict with updated fields.
    """
    result = await db.execute(select(Skill).where(Skill.id == skill_id))
    skill = result.scalar_one()

    result = await db.execute(
        select(AgentReport).join(Run).where(Run.skill_id == skill_id)
    )
    reports = list(result.scalars().all())

    if not reports:
        return {"health_score": 0.0, "top_issue": None, "trend": "stable"}

    success_rate = sum(1 for r in reports if r.success) / len(reports)
    avg_confidence = sum(r.confidence for r in reports) / len(reports)
    health_score = round((success_rate * 60 + (avg_confidence / 10) * 40), 1)

    # Top issue from themes with worst sentiment
    result = await db.execute(
        select(Theme)
        .where(Theme.skill_id == skill_id, Theme.sentiment < 0)
        .order_by(Theme.sentiment.asc())
        .limit(1)
    )
    worst_theme = result.scalar_one_or_none()
    top_issue = worst_theme.label if worst_theme else None

    # Trend based on success rate
    if success_rate >= 0.8:
        trend = "improving"
    elif success_rate <= 0.4:
        trend = "declining"
    else:
        trend = "stable"

    # Update skill
    skill.health_score = health_score
    skill.top_issue = top_issue
    skill.trend = trend
    skill.report_count = len(reports)
    await db.flush()

    return {
        "health_score": health_score,
        "top_issue": top_issue,
        "trend": trend,
        "report_count": len(reports),
    }
