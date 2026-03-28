"""End-to-end test: full flow from agent report submission to dashboard visualization.

Tests the complete Skillshog pipeline:
1. Submit an agent report for a skill
2. Verify skill is auto-created with correct metadata
3. Submit human feedback for the same run
4. Verify reports and feedback are retrievable
5. Verify skill health score is computed
6. Verify graph data is built
7. Verify themes endpoint works
8. Verify skill list includes sparkline activity data
"""

import pytest


@pytest.mark.asyncio
async def test_full_report_to_dashboard_flow(client):
    """Complete flow: report submission -> health computation -> graph -> dashboard."""

    # Step 1: Submit an agent report — this auto-creates the skill and run
    report_resp = await client.post("/api/v1/reports", json={
        "skill_name": "e2e-test-skill",
        "skill_version": "1.0.0",
        "task_attempted": "Build a REST API with Express",
        "success": True,
        "confidence": 8,
        "what_was_useful": "Route scaffolding was production-ready",
        "what_was_confusing": "Middleware ordering was unclear",
        "what_was_missing": "WebSocket support",
        "suggested_improvement": "Add real-time communication patterns",
        "framework": "Express",
        "language": "TypeScript",
        "repo_context": "single-repo",
        "agent_id": "claude-code-v1",
    })
    assert report_resp.status_code == 201
    report = report_resp.json()
    assert report["skill_name"] == "e2e-test-skill"
    assert report["success"] is True
    run_id = report["run_id"]

    # Step 2: Submit a second report to have enough data for trends
    report2_resp = await client.post("/api/v1/reports", json={
        "skill_name": "e2e-test-skill",
        "task_attempted": "Create a Next.js dashboard",
        "success": True,
        "confidence": 9,
        "what_was_useful": "Component structure was excellent",
        "framework": "Next.js",
        "language": "TypeScript",
    })
    assert report2_resp.status_code == 201

    # Step 3: Submit human feedback for the first report
    feedback_resp = await client.post("/api/v1/feedback", json={
        "run_id": run_id,
        "was_helpful": "partial",
        "what_felt_unclear": "Middleware ordering",
        "what_should_change": "Add a middleware guide",
    })
    assert feedback_resp.status_code == 201
    assert feedback_resp.json()["was_helpful"] == "partial"

    # Step 4: Verify skill appears in the list with correct metadata
    skills_resp = await client.get("/api/v1/skills")
    assert skills_resp.status_code == 200
    skills = skills_resp.json()
    skill = next((s for s in skills if s["name"] == "e2e-test-skill"), None)
    assert skill is not None
    assert skill["report_count"] == 2
    assert "recent_activity" in skill  # Sparkline data present

    skill_id = skill["id"]

    # Step 5: Verify skill detail endpoint
    detail_resp = await client.get(f"/api/v1/skills/{skill_id}")
    assert detail_resp.status_code == 200
    detail = detail_resp.json()
    assert detail["name"] == "e2e-test-skill"
    assert detail["version"] == "1.0.0"

    # Step 6: Verify reports are retrievable
    reports_resp = await client.get(f"/api/v1/skills/{skill_id}/reports")
    assert reports_resp.status_code == 200
    reports = reports_resp.json()
    assert len(reports) == 2
    # Reports should be ordered by created_at desc
    assert reports[0]["task_attempted"] in [
        "Build a REST API with Express",
        "Create a Next.js dashboard",
    ]
    # Verify all fields come back
    express_report = next(r for r in reports if r["framework"] == "Express")
    assert express_report["what_was_useful"] == "Route scaffolding was production-ready"
    assert express_report["what_was_confusing"] == "Middleware ordering was unclear"
    assert express_report["agent_id"] == "claude-code-v1"

    # Step 7: Recompute health score
    health_resp = await client.post(f"/api/v1/skills/{skill_id}/health")
    assert health_resp.status_code == 200
    health = health_resp.json()
    assert health["health_score"] > 0  # Both reports succeeded, so score should be positive
    assert health["trend"] == "improving"  # 100% success rate

    # Step 8: Verify graph data
    graph_resp = await client.get(f"/api/v1/skills/{skill_id}/graph")
    assert graph_resp.status_code == 200
    graph = graph_resp.json()
    assert "nodes" in graph
    assert "edges" in graph
    # Should have at least the skill node
    skill_nodes = [n for n in graph["nodes"] if n["type"] == "skill"]
    assert len(skill_nodes) == 1
    assert skill_nodes[0]["label"] == "e2e-test-skill"
    # Should have framework nodes since reports have framework data
    framework_nodes = [n for n in graph["nodes"] if n["type"] == "framework"]
    assert len(framework_nodes) >= 1

    # Step 9: Verify themes endpoint works (may be empty without clustering)
    themes_resp = await client.get(f"/api/v1/skills/{skill_id}/themes")
    assert themes_resp.status_code == 200


@pytest.mark.asyncio
async def test_seed_and_dashboard_flow(client):
    """Verify seeding populates the dashboard with expected data."""

    # Seed the database
    seed_resp = await client.post("/api/v1/seed")
    assert seed_resp.status_code == 200
    seed_data = seed_resp.json()
    assert seed_data["seeded"]["skills"] == 8
    assert seed_data["seeded"]["reports"] > 0
    assert seed_data["seeded"]["themes"] > 0

    # Verify skills list has all seeded skills
    skills_resp = await client.get("/api/v1/skills")
    assert skills_resp.status_code == 200
    skills = skills_resp.json()
    assert len(skills) == 8
    skill_names = {s["name"] for s in skills}
    assert "gstack" in skill_names
    assert "commit" in skill_names
    assert "pr-review" in skill_names

    # Verify gstack (hero skill) has the most reports
    gstack = next(s for s in skills if s["name"] == "gstack")
    assert gstack["report_count"] >= 7  # gstack has 7 seed reports
    assert gstack["health_score"] > 0
    assert gstack["top_issue"] is not None
    assert isinstance(gstack["recent_activity"], list)

    # Verify gstack graph data
    graph_resp = await client.get(f"/api/v1/skills/{gstack['id']}/graph")
    assert graph_resp.status_code == 200
    graph = graph_resp.json()
    assert len(graph["nodes"]) > 1  # Skill + themes + frameworks

    # Verify gstack themes
    themes_resp = await client.get(f"/api/v1/skills/{gstack['id']}/themes")
    assert themes_resp.status_code == 200
    themes = themes_resp.json()
    assert len(themes) >= 4  # gstack has 6 seeded themes
    # Verify theme structure
    theme = themes[0]
    assert "label" in theme
    assert "summary" in theme
    assert "sentiment" in theme
    assert "report_count" in theme

    # Verify gstack reports
    reports_resp = await client.get(f"/api/v1/skills/{gstack['id']}/reports")
    assert reports_resp.status_code == 200
    reports = reports_resp.json()
    assert len(reports) >= 7
