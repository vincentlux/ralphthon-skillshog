import pytest


@pytest.mark.asyncio
async def test_health(client):
    resp = await client.get("/api/v1/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_create_skill(client):
    resp = await client.post("/api/v1/skills", json={
        "name": "test-skill",
        "description": "A test skill",
        "source_url": "https://example.com",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "test-skill"
    assert data["health_score"] == 0.0
    assert data["report_count"] == 0


@pytest.mark.asyncio
async def test_create_duplicate_skill(client):
    await client.post("/api/v1/skills", json={"name": "dup-skill"})
    resp = await client.post("/api/v1/skills", json={"name": "dup-skill"})
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_list_skills(client):
    await client.post("/api/v1/skills", json={"name": "skill-a"})
    await client.post("/api/v1/skills", json={"name": "skill-b"})
    resp = await client.get("/api/v1/skills")
    assert resp.status_code == 200
    assert len(resp.json()) == 2


@pytest.mark.asyncio
async def test_get_skill(client):
    create_resp = await client.post("/api/v1/skills", json={"name": "detail-skill"})
    skill_id = create_resp.json()["id"]
    resp = await client.get(f"/api/v1/skills/{skill_id}")
    assert resp.status_code == 200
    assert resp.json()["name"] == "detail-skill"


@pytest.mark.asyncio
async def test_get_skill_not_found(client):
    resp = await client.get("/api/v1/skills/00000000-0000-0000-0000-000000000000")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_submit_report(client):
    resp = await client.post("/api/v1/reports", json={
        "skill_name": "gstack",
        "task_attempted": "Build a Next.js app",
        "success": True,
        "confidence": 8,
        "what_was_useful": "Great scaffolding",
        "framework": "Next.js",
        "language": "TypeScript",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["skill_name"] == "gstack"
    assert data["success"] is True
    assert data["confidence"] == 8
    assert data["run_id"] is not None


@pytest.mark.asyncio
async def test_submit_report_creates_skill(client):
    """Submitting a report for a non-existent skill auto-creates it."""
    await client.post("/api/v1/reports", json={
        "skill_name": "new-auto-skill",
        "task_attempted": "Test auto-creation",
        "success": True,
        "confidence": 7,
    })
    resp = await client.get("/api/v1/skills")
    names = [s["name"] for s in resp.json()]
    assert "new-auto-skill" in names


@pytest.mark.asyncio
async def test_submit_feedback(client):
    # First create a report to get a run_id
    report_resp = await client.post("/api/v1/reports", json={
        "skill_name": "feedback-test",
        "task_attempted": "Test feedback",
        "success": True,
        "confidence": 7,
    })
    run_id = report_resp.json()["run_id"]

    resp = await client.post("/api/v1/feedback", json={
        "run_id": run_id,
        "was_helpful": "yes",
        "what_felt_unclear": "Nothing",
    })
    assert resp.status_code == 201
    assert resp.json()["was_helpful"] == "yes"


@pytest.mark.asyncio
async def test_submit_feedback_duplicate(client):
    report_resp = await client.post("/api/v1/reports", json={
        "skill_name": "dup-fb-test",
        "task_attempted": "Test dup feedback",
        "success": True,
        "confidence": 5,
    })
    run_id = report_resp.json()["run_id"]

    await client.post("/api/v1/feedback", json={
        "run_id": run_id,
        "was_helpful": "yes",
    })
    resp = await client.post("/api/v1/feedback", json={
        "run_id": run_id,
        "was_helpful": "no",
    })
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_get_skill_reports(client):
    report_resp = await client.post("/api/v1/reports", json={
        "skill_name": "reports-list-test",
        "task_attempted": "Test listing",
        "success": True,
        "confidence": 6,
    })
    # Get the skill id
    skills_resp = await client.get("/api/v1/skills")
    skill = next(s for s in skills_resp.json() if s["name"] == "reports-list-test")

    resp = await client.get(f"/api/v1/skills/{skill['id']}/reports")
    assert resp.status_code == 200
    assert len(resp.json()) == 1


@pytest.mark.asyncio
async def test_get_skill_themes(client):
    create_resp = await client.post("/api/v1/skills", json={"name": "themes-test"})
    skill_id = create_resp.json()["id"]
    resp = await client.get(f"/api/v1/skills/{skill_id}/themes")
    assert resp.status_code == 200
    assert resp.json() == []


@pytest.mark.asyncio
async def test_get_skill_graph(client):
    create_resp = await client.post("/api/v1/skills", json={"name": "graph-test"})
    skill_id = create_resp.json()["id"]
    resp = await client.get(f"/api/v1/skills/{skill_id}/graph")
    assert resp.status_code == 200
    data = resp.json()
    assert "nodes" in data
    assert "edges" in data
    assert len(data["nodes"]) == 1  # Just the skill node
    assert data["nodes"][0]["type"] == "skill"
