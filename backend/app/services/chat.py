import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Skill, Run, AgentReport, Theme, HumanFeedback
from app.schemas.graph import ChatResponse


async def answer_skill_question(
    skill_id: uuid.UUID, question: str, db: AsyncSession
) -> ChatResponse:
    """Answer a question about a skill using its reports and themes.

    For the MVP, this builds a context from the skill's data and returns a
    synthesized answer. A future version will use an LLM for more natural responses.
    """
    # Gather skill context
    result = await db.execute(select(Skill).where(Skill.id == skill_id))
    skill = result.scalar_one()

    result = await db.execute(
        select(AgentReport).join(Run).where(Run.skill_id == skill_id)
    )
    reports = result.scalars().all()

    result = await db.execute(
        select(Theme).where(Theme.skill_id == skill_id).order_by(Theme.report_count.desc())
    )
    themes = result.scalars().all()

    result = await db.execute(
        select(HumanFeedback)
        .join(Run)
        .where(Run.skill_id == skill_id)
    )
    feedbacks = result.scalars().all()

    # Build answer from data
    sources = []
    q = question.lower()

    if not reports:
        return ChatResponse(
            answer=f"No reports yet for '{skill.name}'. Submit some agent reports first.",
            sources=[],
        )

    total = len(reports)
    successes = sum(1 for r in reports if r.success)
    avg_confidence = sum(r.confidence for r in reports) / total if total else 0

    if "dislike" in q or "worst" in q or "confusing" in q or "problem" in q:
        confusing = [r for r in reports if r.what_was_confusing]
        items = [r.what_was_confusing for r in confusing[:5]]
        answer = f"Across {total} reports, agents found these aspects confusing:\n"
        for i, item in enumerate(items, 1):
            answer += f"{i}. {item}\n"
        sources = [{"type": "report", "id": str(r.id)} for r in confusing[:5]]

    elif "best" in q or "work" in q or "useful" in q or "like" in q:
        useful = [r for r in reports if r.what_was_useful]
        items = [r.what_was_useful for r in useful[:5]]
        answer = f"Agents found these aspects most useful:\n"
        for i, item in enumerate(items, 1):
            answer += f"{i}. {item}\n"
        sources = [{"type": "report", "id": str(r.id)} for r in useful[:5]]

    elif "improve" in q or "fix" in q or "change" in q:
        improvements = [r for r in reports if r.suggested_improvement]
        items = [r.suggested_improvement for r in improvements[:5]]
        answer = f"Top suggested improvements from {len(improvements)} reports:\n"
        for i, item in enumerate(items, 1):
            answer += f"{i}. {item}\n"
        sources = [{"type": "report", "id": str(r.id)} for r in improvements[:5]]

    elif "theme" in q or "pattern" in q or "cluster" in q:
        if themes:
            answer = f"Found {len(themes)} themes for '{skill.name}':\n"
            for t in themes[:8]:
                sentiment = "positive" if t.sentiment > 0 else "negative" if t.sentiment < 0 else "neutral"
                answer += f"- {t.label} ({t.report_count} reports, {sentiment})\n"
            sources = [{"type": "theme", "id": str(t.id)} for t in themes[:8]]
        else:
            answer = "No themes have been computed yet. Run the clustering pipeline first."

    else:
        answer = (
            f"**{skill.name}** — {total} reports, {successes}/{total} successful, "
            f"avg confidence {avg_confidence:.1f}/10.\n\n"
        )
        if themes:
            answer += "Top themes:\n"
            for t in themes[:3]:
                answer += f"- {t.label} ({t.report_count} reports)\n"
        if feedbacks:
            helpful = sum(1 for f in feedbacks if f.was_helpful == "yes")
            answer += f"\nHuman feedback: {helpful}/{len(feedbacks)} found it helpful."

    return ChatResponse(answer=answer, sources=sources)
