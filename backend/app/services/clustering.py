"""Semantic clustering pipeline.

Groups agent report embeddings into themes using HDBSCAN.
Creates/updates Theme records with labels, summaries, and centroids.
Falls back to simpler clustering when HDBSCAN finds no clusters.
"""
import logging
import uuid
from typing import Sequence

import numpy as np
from hdbscan import HDBSCAN
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AgentReport, Run, Theme, report_themes
from app.services.embeddings import embed_reports_for_skill

logger = logging.getLogger(__name__)

# Minimum reports needed before clustering makes sense
MIN_REPORTS_FOR_CLUSTERING = 3


def _compute_sentiment(reports: list[AgentReport]) -> float:
    """Compute sentiment from -1.0 to 1.0 based on success rate and confidence."""
    if not reports:
        return 0.0
    success_rate = sum(1 for r in reports if r.success) / len(reports)
    avg_confidence = sum(r.confidence for r in reports) / len(reports)
    # Map success_rate (0-1) and confidence (0-10) to sentiment (-1 to 1)
    # High success + high confidence = positive, low both = negative
    return round((success_rate * 2 - 1) * 0.6 + (avg_confidence / 10 * 2 - 1) * 0.4, 2)


def _generate_label(reports: list[AgentReport]) -> str:
    """Generate a human-readable label from the report cluster."""
    # Strategy: pick the dominant characteristic of the cluster
    success_rate = sum(1 for r in reports if r.success) / len(reports) if reports else 0

    # Check for dominant framework
    frameworks = [r.framework for r in reports if r.framework]
    if frameworks:
        from collections import Counter
        top_fw = Counter(frameworks).most_common(1)[0][0]
        fw_ratio = Counter(frameworks)[top_fw] / len(reports)
        if fw_ratio >= 0.5:
            if success_rate >= 0.7:
                return f"Works well for {top_fw}"
            elif success_rate <= 0.3:
                return f"Fails on {top_fw}"

    # Check for dominant confusion/issue
    confusing = [r.what_was_confusing for r in reports if r.what_was_confusing]
    if confusing and success_rate < 0.5:
        # Use the shortest confusion text as representative
        shortest = min(confusing, key=len)
        if len(shortest) <= 60:
            return shortest
        return shortest[:57] + "..."

    # Check for dominant useful aspect
    useful = [r.what_was_useful for r in reports if r.what_was_useful]
    if useful and success_rate > 0.6:
        shortest = min(useful, key=len)
        if len(shortest) <= 60:
            return shortest
        return shortest[:57] + "..."

    # Fallback labels
    if success_rate >= 0.7:
        return "Generally successful usage"
    elif success_rate <= 0.3:
        return "Frequent failures"
    return "Mixed results"


def _generate_summary(reports: list[AgentReport]) -> str:
    """Generate a summary paragraph from a cluster of reports."""
    total = len(reports)
    successes = sum(1 for r in reports if r.success)
    avg_conf = sum(r.confidence for r in reports) / total if total else 0

    parts = [f"Based on {total} reports: {successes}/{total} successful, avg confidence {avg_conf:.1f}/10."]

    frameworks = set(r.framework for r in reports if r.framework)
    if frameworks:
        parts.append(f"Frameworks: {', '.join(sorted(frameworks))}.")

    confusing = [r.what_was_confusing for r in reports if r.what_was_confusing]
    if confusing:
        parts.append(f"Common issues: {confusing[0]}")

    useful = [r.what_was_useful for r in reports if r.what_was_useful]
    if useful:
        parts.append(f"Valued: {useful[0]}")

    return " ".join(parts)


async def cluster_skill_reports(skill_id: uuid.UUID, db: AsyncSession) -> list[Theme]:
    """Run the full clustering pipeline for a skill.

    1. Ensure all reports have embeddings
    2. Run HDBSCAN on the embedding vectors
    3. Create Theme records for each cluster
    4. Link reports to their themes
    5. Compute centroids and sentiments

    Returns the created themes.
    """
    # Step 1: Ensure embeddings exist
    embedded_count = await embed_reports_for_skill(skill_id, db)
    if embedded_count > 0:
        logger.info(f"Computed {embedded_count} new embeddings for skill {skill_id}")

    # Step 2: Load all reports with embeddings
    result = await db.execute(
        select(AgentReport)
        .join(Run)
        .where(Run.skill_id == skill_id, AgentReport.embedding.isnot(None))
    )
    reports_with_embeddings = list(result.scalars().all())

    # Also load reports WITHOUT embeddings (for non-embedding fallback)
    result = await db.execute(
        select(AgentReport).join(Run).where(Run.skill_id == skill_id)
    )
    all_reports = list(result.scalars().all())

    if len(all_reports) < MIN_REPORTS_FOR_CLUSTERING:
        logger.info(f"Only {len(all_reports)} reports for skill {skill_id} — too few to cluster")
        return []

    # Step 3: Clear existing auto-generated themes for this skill
    # (Keep manually seeded themes by checking if centroid is set — but for simplicity,
    # replace all themes when clustering runs)
    await db.execute(delete(report_themes).where(
        report_themes.c.theme_id.in_(
            select(Theme.id).where(Theme.skill_id == skill_id)
        )
    ))
    await db.execute(delete(Theme).where(Theme.skill_id == skill_id))
    await db.flush()

    # Step 4: Cluster
    if len(reports_with_embeddings) >= MIN_REPORTS_FOR_CLUSTERING:
        themes = await _cluster_with_embeddings(skill_id, reports_with_embeddings, db)
    else:
        # Fallback: heuristic clustering by framework/success
        themes = await _cluster_heuristic(skill_id, all_reports, db)

    await db.flush()
    return themes


async def _cluster_with_embeddings(
    skill_id: uuid.UUID,
    reports: list[AgentReport],
    db: AsyncSession,
) -> list[Theme]:
    """Cluster reports using HDBSCAN on their embeddings."""
    embeddings = np.array([r.embedding for r in reports])

    clusterer = HDBSCAN(
        min_cluster_size=max(2, len(reports) // 5),
        min_samples=1,
        metric="euclidean",
    )
    labels = clusterer.fit_predict(embeddings)

    # Group reports by cluster label (-1 = noise)
    clusters: dict[int, list[AgentReport]] = {}
    for report, label in zip(reports, labels):
        clusters.setdefault(label, []).append(report)

    themes = []
    for label, cluster_reports in sorted(clusters.items()):
        if label == -1:
            # Noise points — only create a theme if there are many
            if len(cluster_reports) < 2:
                continue
            theme_label = "Uncategorized reports"
        else:
            theme_label = _generate_label(cluster_reports)

        # Compute centroid
        cluster_embeddings = np.array([r.embedding for r in cluster_reports])
        centroid = cluster_embeddings.mean(axis=0).tolist()

        theme = Theme(
            skill_id=skill_id,
            label=theme_label,
            summary=_generate_summary(cluster_reports),
            report_count=len(cluster_reports),
            sentiment=_compute_sentiment(cluster_reports),
            centroid=centroid,
        )
        db.add(theme)
        await db.flush()

        # Link reports to theme
        for report in cluster_reports:
            await db.execute(report_themes.insert().values(
                report_id=report.id, theme_id=theme.id
            ))

        themes.append(theme)

    return themes


async def _cluster_heuristic(
    skill_id: uuid.UUID,
    reports: list[AgentReport],
    db: AsyncSession,
) -> list[Theme]:
    """Fallback clustering without embeddings — groups by framework and success."""
    groups: dict[str, list[AgentReport]] = {}

    for report in reports:
        key_parts = []
        if report.framework:
            key_parts.append(report.framework)
        else:
            key_parts.append("general")
        key_parts.append("success" if report.success else "failure")
        key = "|".join(key_parts)
        groups.setdefault(key, []).append(report)

    themes = []
    for key, group_reports in groups.items():
        if len(group_reports) < 1:
            continue

        theme = Theme(
            skill_id=skill_id,
            label=_generate_label(group_reports),
            summary=_generate_summary(group_reports),
            report_count=len(group_reports),
            sentiment=_compute_sentiment(group_reports),
        )
        db.add(theme)
        await db.flush()

        for report in group_reports:
            await db.execute(report_themes.insert().values(
                report_id=report.id, theme_id=theme.id
            ))

        themes.append(theme)

    return themes
