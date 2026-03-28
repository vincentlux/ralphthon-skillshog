"""Embedding pipeline for agent reports.

Computes OpenAI embeddings for report text fields and stores them
in the pgvector column. Gracefully degrades when no API key is configured.
"""
import logging
from typing import Sequence

from openai import AsyncOpenAI
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models import AgentReport, Run

logger = logging.getLogger(__name__)

# Lazy-initialized client (only when API key is present)
_client: AsyncOpenAI | None = None


def _get_client() -> AsyncOpenAI | None:
    global _client
    if not settings.openai_api_key:
        return None
    if _client is None:
        _client = AsyncOpenAI(api_key=settings.openai_api_key)
    return _client


def build_report_text(report: AgentReport) -> str:
    """Concatenate report text fields into a single string for embedding."""
    parts = [f"Task: {report.task_attempted}"]
    if report.what_was_useful:
        parts.append(f"Useful: {report.what_was_useful}")
    if report.what_was_confusing:
        parts.append(f"Confusing: {report.what_was_confusing}")
    if report.what_was_missing:
        parts.append(f"Missing: {report.what_was_missing}")
    if report.suggested_improvement:
        parts.append(f"Suggestion: {report.suggested_improvement}")
    if report.framework:
        parts.append(f"Framework: {report.framework}")
    if report.repo_context:
        parts.append(f"Context: {report.repo_context}")
    outcome = "succeeded" if report.success else "failed"
    parts.append(f"Outcome: {outcome}, confidence {report.confidence}/10")
    return "\n".join(parts)


async def compute_embeddings(texts: list[str]) -> list[list[float]] | None:
    """Compute embeddings for a batch of texts. Returns None if no API key."""
    client = _get_client()
    if client is None:
        logger.info("No OpenAI API key configured — skipping embeddings")
        return None

    response = await client.embeddings.create(
        input=texts,
        model=settings.embedding_model,
        dimensions=settings.embedding_dimensions,
    )
    return [item.embedding for item in response.data]


async def embed_report(report: AgentReport, db: AsyncSession) -> bool:
    """Compute and store embedding for a single report. Returns True if computed."""
    text = build_report_text(report)
    embeddings = await compute_embeddings([text])
    if embeddings is None:
        return False
    report.embedding = embeddings[0]
    await db.flush()
    return True


async def embed_reports_for_skill(skill_id, db: AsyncSession) -> int:
    """Compute embeddings for all unembedded reports of a skill. Returns count."""
    result = await db.execute(
        select(AgentReport)
        .join(Run)
        .where(Run.skill_id == skill_id, AgentReport.embedding.is_(None))
    )
    reports = result.scalars().all()
    if not reports:
        return 0

    texts = [build_report_text(r) for r in reports]
    embeddings = await compute_embeddings(texts)
    if embeddings is None:
        return 0

    for report, emb in zip(reports, embeddings):
        report.embedding = emb

    await db.flush()
    return len(reports)
