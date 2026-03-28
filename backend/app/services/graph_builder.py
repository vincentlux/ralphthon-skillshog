import uuid

import networkx as nx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Skill, Run, AgentReport, Theme, HumanFeedback
from app.schemas.graph import KnowledgeGraph, GraphNode, GraphEdge


async def build_skill_graph(skill_id: uuid.UUID, db: AsyncSession) -> KnowledgeGraph:
    """Build a knowledge graph for a skill from its reports, themes, and feedback."""
    G = nx.DiGraph()
    nodes: list[GraphNode] = []
    edges: list[GraphEdge] = []

    # Get skill
    result = await db.execute(select(Skill).where(Skill.id == skill_id))
    skill = result.scalar_one()
    skill_node_id = f"skill:{skill.id}"
    nodes.append(GraphNode(
        id=skill_node_id,
        type="skill",
        label=skill.name,
        data={"health_score": skill.health_score, "report_count": skill.report_count},
    ))

    # Get themes
    result = await db.execute(
        select(Theme).where(Theme.skill_id == skill_id).order_by(Theme.report_count.desc())
    )
    themes = result.scalars().all()
    for theme in themes:
        theme_node_id = f"theme:{theme.id}"
        nodes.append(GraphNode(
            id=theme_node_id,
            type="theme",
            label=theme.label,
            data={
                "summary": theme.summary,
                "report_count": theme.report_count,
                "sentiment": theme.sentiment,
            },
        ))
        edges.append(GraphEdge(source=skill_node_id, target=theme_node_id, type="mentions"))

    # Get reports and extract framework/context nodes
    result = await db.execute(
        select(AgentReport).join(Run).where(Run.skill_id == skill_id)
    )
    reports = result.scalars().all()

    frameworks: dict[str, dict] = {}
    failure_modes: dict[str, int] = {}
    suggested_fixes: dict[str, int] = {}

    for report in reports:
        if report.framework and report.framework not in frameworks:
            fw_node_id = f"framework:{report.framework}"
            frameworks[report.framework] = {"success": 0, "fail": 0}
            nodes.append(GraphNode(
                id=fw_node_id,
                type="framework",
                label=report.framework,
            ))

        if report.framework:
            if report.success:
                frameworks[report.framework]["success"] += 1
            else:
                frameworks[report.framework]["fail"] += 1

        if not report.success and report.what_was_confusing:
            key = report.what_was_confusing[:80]
            failure_modes[key] = failure_modes.get(key, 0) + 1

        if report.suggested_improvement:
            key = report.suggested_improvement[:80]
            suggested_fixes[key] = suggested_fixes.get(key, 0) + 1

    # Add framework edges based on success ratio
    for fw, counts in frameworks.items():
        fw_node_id = f"framework:{fw}"
        total = counts["success"] + counts["fail"]
        if total > 0 and counts["success"] / total >= 0.6:
            edges.append(GraphEdge(source=skill_node_id, target=fw_node_id, type="works_well_for"))
        elif total > 0 and counts["fail"] / total > 0.4:
            edges.append(GraphEdge(source=skill_node_id, target=fw_node_id, type="fails_on"))

    # Add top failure modes as nodes
    for desc, count in sorted(failure_modes.items(), key=lambda x: -x[1])[:5]:
        fm_id = f"failure:{hash(desc)}"
        nodes.append(GraphNode(id=fm_id, type="failure_mode", label=desc, data={"count": count}))
        edges.append(GraphEdge(source=skill_node_id, target=fm_id, type="mentions"))

    # Add top suggested fixes as nodes
    for desc, count in sorted(suggested_fixes.items(), key=lambda x: -x[1])[:5]:
        sf_id = f"fix:{hash(desc)}"
        nodes.append(GraphNode(id=sf_id, type="suggested_fix", label=desc, data={"count": count}))
        # Link fix to most relevant theme if possible
        if themes:
            edges.append(GraphEdge(source=sf_id, target=f"theme:{themes[0].id}", type="suggests_fix_for"))

    return KnowledgeGraph(nodes=nodes, edges=edges)
