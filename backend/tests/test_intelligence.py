"""Tests for Phase 2: Intelligence Layer — embeddings, clustering, health scores."""
import uuid
from unittest.mock import AsyncMock, patch

import pytest

from app.models import AgentReport, Run, Skill, Theme


# -- Embedding service tests --

def test_build_report_text():
    """build_report_text concatenates report fields into embeddable text."""
    from app.services.embeddings import build_report_text

    report = AgentReport(
        id=uuid.uuid4(),
        run_id=uuid.uuid4(),
        skill_name="gstack",
        task_attempted="Build a Next.js app",
        success=True,
        confidence=8,
        what_was_useful="Great scaffolding",
        what_was_confusing=None,
        what_was_missing="Monorepo support",
        suggested_improvement=None,
        framework="Next.js",
        repo_context="single-repo",
    )
    text = build_report_text(report)
    assert "Task: Build a Next.js app" in text
    assert "Useful: Great scaffolding" in text
    assert "Missing: Monorepo support" in text
    assert "Framework: Next.js" in text
    assert "Outcome: succeeded, confidence 8/10" in text
    # Fields that are None should not appear
    assert "Confusing:" not in text
    assert "Suggestion:" not in text


def test_build_report_text_failure():
    """build_report_text correctly marks failures."""
    from app.services.embeddings import build_report_text

    report = AgentReport(
        id=uuid.uuid4(),
        run_id=uuid.uuid4(),
        skill_name="test",
        task_attempted="Do something",
        success=False,
        confidence=3,
    )
    text = build_report_text(report)
    assert "Outcome: failed, confidence 3/10" in text


@pytest.mark.asyncio
async def test_compute_embeddings_no_api_key():
    """Without an API key, compute_embeddings returns None."""
    from app.services.embeddings import compute_embeddings

    with patch("app.services.embeddings.settings") as mock_settings:
        mock_settings.openai_api_key = ""
        # Reset the cached client
        import app.services.embeddings as emb_module
        emb_module._client = None
        result = await compute_embeddings(["test text"])
        assert result is None


# -- Clustering service tests --

def test_compute_sentiment():
    """Sentiment ranges from -1 to 1 based on success/confidence."""
    from app.services.clustering import _compute_sentiment

    # All successful, high confidence
    reports_good = [
        AgentReport(id=uuid.uuid4(), run_id=uuid.uuid4(), skill_name="x",
                    task_attempted="t", success=True, confidence=9),
        AgentReport(id=uuid.uuid4(), run_id=uuid.uuid4(), skill_name="x",
                    task_attempted="t", success=True, confidence=10),
    ]
    sentiment = _compute_sentiment(reports_good)
    assert sentiment > 0.5

    # All failed, low confidence
    reports_bad = [
        AgentReport(id=uuid.uuid4(), run_id=uuid.uuid4(), skill_name="x",
                    task_attempted="t", success=False, confidence=2),
        AgentReport(id=uuid.uuid4(), run_id=uuid.uuid4(), skill_name="x",
                    task_attempted="t", success=False, confidence=1),
    ]
    sentiment = _compute_sentiment(reports_bad)
    assert sentiment < -0.5

    # Empty list
    assert _compute_sentiment([]) == 0.0


def test_generate_label_framework():
    """Labels reflect dominant framework when present."""
    from app.services.clustering import _generate_label

    reports = [
        AgentReport(id=uuid.uuid4(), run_id=uuid.uuid4(), skill_name="x",
                    task_attempted="t", success=True, confidence=8, framework="Next.js"),
        AgentReport(id=uuid.uuid4(), run_id=uuid.uuid4(), skill_name="x",
                    task_attempted="t", success=True, confidence=9, framework="Next.js"),
    ]
    label = _generate_label(reports)
    assert "Next.js" in label
    assert "Works well" in label


def test_generate_label_failures():
    """Labels reflect failure mode when success rate is low."""
    from app.services.clustering import _generate_label

    reports = [
        AgentReport(id=uuid.uuid4(), run_id=uuid.uuid4(), skill_name="x",
                    task_attempted="t", success=False, confidence=2, framework="Django"),
        AgentReport(id=uuid.uuid4(), run_id=uuid.uuid4(), skill_name="x",
                    task_attempted="t", success=False, confidence=3, framework="Django"),
    ]
    label = _generate_label(reports)
    assert "Django" in label
    assert "Fails" in label


def test_generate_summary():
    """Summary includes report count and success stats."""
    from app.services.clustering import _generate_summary

    reports = [
        AgentReport(id=uuid.uuid4(), run_id=uuid.uuid4(), skill_name="x",
                    task_attempted="t", success=True, confidence=8, framework="React"),
        AgentReport(id=uuid.uuid4(), run_id=uuid.uuid4(), skill_name="x",
                    task_attempted="t", success=False, confidence=4, framework="React"),
    ]
    summary = _generate_summary(reports)
    assert "2 reports" in summary
    assert "1/2 successful" in summary
    assert "React" in summary


# -- Heuristic clustering (no embeddings needed) --

@pytest.mark.asyncio
async def test_cluster_heuristic_via_api(client):
    """Clustering endpoint works without embeddings via heuristic fallback."""
    # Create skill with enough reports for clustering
    for i in range(4):
        await client.post("/api/v1/reports", json={
            "skill_name": "cluster-test-skill",
            "task_attempted": f"Task {i}",
            "success": i % 2 == 0,
            "confidence": 5 + i,
            "framework": "React" if i < 2 else "Django",
        })

    # Get the skill id
    skills_resp = await client.get("/api/v1/skills")
    skill = next(s for s in skills_resp.json() if s["name"] == "cluster-test-skill")
    skill_id = skill["id"]

    # Trigger clustering
    resp = await client.post(f"/api/v1/skills/{skill_id}/cluster")
    assert resp.status_code == 200
    themes = resp.json()
    assert len(themes) > 0
    # Each theme should have a label and report_count
    for theme in themes:
        assert "label" in theme
        assert "report_count" in theme
        assert theme["report_count"] > 0


@pytest.mark.asyncio
async def test_cluster_too_few_reports(client):
    """Clustering with fewer than MIN_REPORTS returns empty list."""
    resp = await client.post("/api/v1/reports", json={
        "skill_name": "tiny-skill",
        "task_attempted": "Only one report",
        "success": True,
        "confidence": 5,
    })
    skills_resp = await client.get("/api/v1/skills")
    skill = next(s for s in skills_resp.json() if s["name"] == "tiny-skill")

    resp = await client.post(f"/api/v1/skills/{skill['id']}/cluster")
    assert resp.status_code == 200
    assert resp.json() == []


# -- Health score tests --

@pytest.mark.asyncio
async def test_health_score_computation(client):
    """Health score endpoint computes correctly from reports."""
    # Create reports with known success/confidence
    for success, conf in [(True, 10), (True, 8), (False, 4)]:
        await client.post("/api/v1/reports", json={
            "skill_name": "health-test-skill",
            "task_attempted": "Health test",
            "success": success,
            "confidence": conf,
        })

    skills_resp = await client.get("/api/v1/skills")
    skill = next(s for s in skills_resp.json() if s["name"] == "health-test-skill")

    resp = await client.post(f"/api/v1/skills/{skill['id']}/health")
    assert resp.status_code == 200
    data = resp.json()

    # 2/3 success = 0.667 success rate
    # avg confidence = (10+8+4)/3 = 7.33
    # health = 0.667*60 + (7.33/10)*40 = 40.0 + 29.3 = 69.3
    assert 69.0 <= data["health_score"] <= 70.0
    assert data["trend"] == "stable"
    assert data["report_count"] == 3


@pytest.mark.asyncio
async def test_health_score_no_reports(client):
    """Health score returns defaults when no reports exist."""
    create_resp = await client.post("/api/v1/skills", json={"name": "empty-health"})
    skill_id = create_resp.json()["id"]

    resp = await client.post(f"/api/v1/skills/{skill_id}/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["health_score"] == 0.0
    assert data["trend"] == "stable"


@pytest.mark.asyncio
async def test_health_score_updates_skill(client):
    """Health score computation updates the skill record."""
    for _ in range(3):
        await client.post("/api/v1/reports", json={
            "skill_name": "update-test",
            "task_attempted": "Score update test",
            "success": True,
            "confidence": 9,
        })

    skills_resp = await client.get("/api/v1/skills")
    skill = next(s for s in skills_resp.json() if s["name"] == "update-test")

    await client.post(f"/api/v1/skills/{skill['id']}/health")

    # Re-fetch skill and verify it was updated
    resp = await client.get(f"/api/v1/skills/{skill['id']}")
    assert resp.status_code == 200
    data = resp.json()
    assert data["health_score"] > 0
    assert data["trend"] == "improving"


@pytest.mark.asyncio
async def test_cluster_not_found(client):
    """Clustering a non-existent skill returns 404."""
    resp = await client.post("/api/v1/skills/00000000-0000-0000-0000-000000000000/cluster")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_health_not_found(client):
    """Health score for a non-existent skill returns 404."""
    resp = await client.post("/api/v1/skills/00000000-0000-0000-0000-000000000000/health")
    assert resp.status_code == 404
