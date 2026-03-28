"""Seed the database with curated skill data."""
import asyncio
import logging
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import async_session
from app.models import Skill, Run, AgentReport, HumanFeedback, Theme
from seed.skills_data import SKILLS, AGENT_REPORTS, HUMAN_FEEDBACK, THEMES

logger = logging.getLogger(__name__)


async def seed_all(db: AsyncSession) -> dict:
    """Seed skills, reports, feedback, and themes. Returns counts."""
    counts = {"skills": 0, "reports": 0, "feedback": 0, "themes": 0}

    # Seed skills
    skill_map: dict[str, Skill] = {}
    for skill_data in SKILLS:
        existing = await db.execute(select(Skill).where(Skill.name == skill_data["name"]))
        if existing.scalar_one_or_none():
            continue
        skill = Skill(**skill_data)
        db.add(skill)
        await db.flush()
        skill_map[skill.name] = skill
        counts["skills"] += 1

    if not skill_map:
        # Skills already exist — load them
        for skill_data in SKILLS:
            result = await db.execute(select(Skill).where(Skill.name == skill_data["name"]))
            skill = result.scalar_one_or_none()
            if skill:
                skill_map[skill.name] = skill

    # Seed reports
    report_objects: list[AgentReport] = []
    for report_data in AGENT_REPORTS:
        skill = skill_map.get(report_data["skill_name"])
        if not skill:
            continue

        run = Run(skill_id=skill.id)
        db.add(run)
        await db.flush()

        report = AgentReport(run_id=run.id, **report_data)
        db.add(report)
        await db.flush()
        report_objects.append(report)

        skill.report_count += 1
        counts["reports"] += 1

    # Seed human feedback
    for fb_data in HUMAN_FEEDBACK:
        idx = fb_data["report_index"]
        if idx >= len(report_objects):
            continue
        report = report_objects[idx]
        feedback = HumanFeedback(
            run_id=report.run_id,
            was_helpful=fb_data["was_helpful"],
            what_felt_unclear=fb_data["what_felt_unclear"],
            what_should_change=fb_data["what_should_change"],
        )
        db.add(feedback)
        counts["feedback"] += 1

    # Seed themes
    for skill_name, theme_list in THEMES.items():
        skill = skill_map.get(skill_name)
        if not skill:
            continue
        for theme_data in theme_list:
            theme = Theme(skill_id=skill.id, **theme_data)
            db.add(theme)
            counts["themes"] += 1

    # Compute health scores
    for skill in skill_map.values():
        reports = [r for r in report_objects if r.skill_name == skill.name]
        if reports:
            success_rate = sum(1 for r in reports if r.success) / len(reports)
            avg_confidence = sum(r.confidence for r in reports) / len(reports)
            skill.health_score = round((success_rate * 60 + (avg_confidence / 10) * 40), 1)

            # Set top issue from themes
            skill_themes = THEMES.get(skill.name, [])
            negative_themes = [t for t in skill_themes if t["sentiment"] < 0]
            if negative_themes:
                worst = min(negative_themes, key=lambda t: t["sentiment"])
                skill.top_issue = worst["label"]

            # Set trend
            if success_rate >= 0.8:
                skill.trend = "improving"
            elif success_rate <= 0.4:
                skill.trend = "declining"
            else:
                skill.trend = "stable"

    await db.commit()

    # Optionally compute embeddings for seeded reports
    try:
        from app.services.embeddings import embed_reports_for_skill
        for skill in skill_map.values():
            embedded = await embed_reports_for_skill(skill.id, db)
            if embedded > 0:
                logger.info(f"Computed {embedded} embeddings for {skill.name}")
        await db.commit()
    except Exception:
        logger.info("Embedding computation skipped (no API key or error)")

    return counts


async def main():
    async with async_session() as db:
        counts = await seed_all(db)
        print(f"Seeded: {counts}")


if __name__ == "__main__":
    asyncio.run(main())
