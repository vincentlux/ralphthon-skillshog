"""One-click demo endpoint: submits a live agent report + human feedback for gstack."""

import logging
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models import Skill, Run, AgentReport, HumanFeedback
from app.services.embeddings import embed_report
from app.services.health import compute_health_score
from app.services.clustering import cluster_skill_reports

logger = logging.getLogger(__name__)

router = APIRouter(tags=["demo"])


DEMO_REPORT = {
    "skill_name": "gstack",
    "skill_version": "1.0.0",
    "task_attempted": "Scaffold a SvelteKit project with Prisma ORM and authentication",
    "success": True,
    "confidence": 6,
    "what_was_useful": "Project structure was well-organized, good separation of concerns",
    "what_was_confusing": "Auth setup instructions reference Next.js patterns that don't apply to SvelteKit",
    "what_was_missing": "No SvelteKit-specific examples or adapter configuration guidance",
    "suggested_improvement": "Add framework-specific templates or detect the target framework and adjust instructions",
    "framework": "SvelteKit",
    "language": "TypeScript",
    "repo_context": "new-project",
    "agent_id": "claude-code-demo",
}

DEMO_FEEDBACK = {
    "was_helpful": "partial",
    "what_felt_unclear": "The auth setup steps were written for Next.js, not SvelteKit",
    "what_should_change": "Detect the framework being used and provide framework-specific instructions",
}


@router.post("/demo")
async def run_demo(db: AsyncSession = Depends(get_db)):
    """Submit a live demo report for gstack with human feedback.

    This simulates the full feedback loop:
    1. Agent submits a self-report after using gstack
    2. Human provides quick feedback
    3. Health score is recomputed
    4. Clustering is re-run
    """
    # Find or create gstack
    result = await db.execute(select(Skill).where(Skill.name == "gstack"))
    skill = result.scalar_one_or_none()
    if not skill:
        skill = Skill(
            name="gstack",
            description="Full-stack development assistant by Garry Tan.",
            source_url="https://github.com/garrytan/gstack",
            version="1.0.0",
        )
        db.add(skill)
        await db.flush()

    # Create run
    run = Run(skill_id=skill.id)
    db.add(run)
    await db.flush()

    # Create agent report
    report = AgentReport(run_id=run.id, **DEMO_REPORT)
    db.add(report)
    skill.report_count += 1

    # Compute embedding (best-effort)
    try:
        await embed_report(report, db)
    except Exception:
        logger.warning("Demo: embedding computation skipped", exc_info=True)

    await db.flush()

    # Create human feedback
    feedback = HumanFeedback(
        run_id=run.id,
        **DEMO_FEEDBACK,
    )
    db.add(feedback)
    await db.commit()

    # Recompute health
    try:
        await compute_health_score(skill.id, db)
    except Exception:
        logger.warning("Demo: health recomputation failed", exc_info=True)

    # Re-cluster
    try:
        await cluster_skill_reports(skill.id, db)
    except Exception:
        logger.warning("Demo: clustering failed", exc_info=True)

    # Refresh to get updated values
    await db.refresh(skill)
    await db.refresh(report)
    await db.refresh(feedback)

    return {
        "status": "ok",
        "message": "Live demo report submitted for gstack",
        "report": {
            "id": str(report.id),
            "run_id": str(run.id),
            "skill_name": report.skill_name,
            "task_attempted": report.task_attempted,
            "success": report.success,
            "confidence": report.confidence,
            "framework": report.framework,
        },
        "feedback": {
            "id": str(feedback.id),
            "was_helpful": feedback.was_helpful,
        },
        "skill": {
            "id": str(skill.id),
            "health_score": skill.health_score,
            "report_count": skill.report_count,
            "trend": skill.trend,
        },
    }
