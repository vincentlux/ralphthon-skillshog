#!/usr/bin/env python3
"""Skillshog live demo flow.

Demonstrates the end-to-end pipeline:
1. Seed the database with curated skills
2. Simulate an agent using gstack
3. Submit a live agent report via the ingestion API
4. Submit human feedback for the same run
5. Trigger clustering and health recomputation
6. Print the updated dashboard state

Usage:
    # Start the backend first:
    #   cd backend && uvicorn app.main:app --reload --port 8000

    # Run the demo:
    python scripts/demo_flow.py

    # Custom API URL:
    python scripts/demo_flow.py --api-url http://example.com/api/v1
"""

import argparse
import json
import sys
import time
import urllib.error
import urllib.request


DEFAULT_API_URL = "http://localhost:8000/api/v1"


def post_json(url: str, data: dict | None = None) -> dict:
    body = json.dumps(data).encode("utf-8") if data else b""
    req = urllib.request.Request(
        url,
        data=body if data else None,
        headers={"Content-Type": "application/json"} if data else {},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        error_body = e.read().decode("utf-8") if e.fp else ""
        print(f"  ERROR {e.code}: {error_body}", file=sys.stderr)
        sys.exit(1)
    except urllib.error.URLError as e:
        print(f"  Connection error: {e.reason}", file=sys.stderr)
        print("  Is the Skillshog backend running on port 8000?", file=sys.stderr)
        sys.exit(1)


def get_json(url: str) -> dict | list:
    req = urllib.request.Request(url)
    try:
        with urllib.request.urlopen(req) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        error_body = e.read().decode("utf-8") if e.fp else ""
        print(f"  ERROR {e.code}: {error_body}", file=sys.stderr)
        sys.exit(1)
    except urllib.error.URLError as e:
        print(f"  Connection error: {e.reason}", file=sys.stderr)
        sys.exit(1)


def step(num: int, description: str):
    print(f"\n{'='*60}")
    print(f"  Step {num}: {description}")
    print(f"{'='*60}\n")


def main():
    parser = argparse.ArgumentParser(description="Skillshog live demo flow")
    parser.add_argument("--api-url", default=DEFAULT_API_URL, help="API base URL")
    parser.add_argument("--skip-seed", action="store_true", help="Skip seeding the database")
    args = parser.parse_args()

    api = args.api_url.rstrip("/")

    print("\n" + "=" * 60)
    print("  SKILLSHOG LIVE DEMO")
    print("  Observability for Coding-Agent Skills")
    print("=" * 60)

    # Step 1: Seed the database
    if not args.skip_seed:
        step(1, "Seed the database with curated skills")
        result = post_json(f"{api}/seed")
        print(f"  Seeded: {json.dumps(result, indent=2)}")
    else:
        step(1, "Skipping seed (--skip-seed)")

    # Step 2: Show the current skills
    step(2, "Current skills on the dashboard")
    skills = get_json(f"{api}/skills")
    print(f"  {len(skills)} skills tracked:\n")
    for s in skills:
        health = s.get("health_score", 0)
        trend = s.get("trend", "stable")
        count = s.get("report_count", 0)
        issue = s.get("top_issue", "none")
        print(f"    {s['name']:15s}  health={health:5.1f}  reports={count:2d}  trend={trend:10s}  top_issue={issue}")

    # Step 3: Simulate an agent using gstack
    step(3, "Agent uses gstack to scaffold a SvelteKit project")
    print("  [Simulating] Agent invokes gstack skill...")
    print("  [Simulating] gstack generates project structure for SvelteKit + Prisma...")
    print("  [Simulating] Agent completes the task with partial success.")
    time.sleep(0.5)

    # Step 4: Feedback skill collects and submits agent report
    step(4, "Feedback skill submits a LIVE agent report")
    live_report = {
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
    print(f"  Report payload:\n{json.dumps(live_report, indent=4)}\n")
    report_result = post_json(f"{api}/reports", live_report)
    run_id = report_result["run_id"]
    print(f"  Report submitted! run_id: {run_id}")

    # Step 5: Human feedback
    step(5, "Human provides quick feedback")
    human_feedback = {
        "run_id": run_id,
        "was_helpful": "partial",
        "what_felt_unclear": "The auth setup steps were written for Next.js, not SvelteKit",
        "what_should_change": "Detect the framework being used and provide framework-specific instructions",
    }
    print(f"  Human says: was_helpful={human_feedback['was_helpful']}")
    print(f"  Human says: \"{human_feedback['what_felt_unclear']}\"")
    fb_result = post_json(f"{api}/feedback", human_feedback)
    print(f"  Feedback attached! feedback_id: {fb_result['id']}")

    # Step 6: Trigger intelligence pipeline
    step(6, "Trigger clustering and health recomputation for gstack")

    # Find gstack skill ID
    gstack = next((s for s in skills if s["name"] == "gstack"), None)
    if gstack:
        gstack_id = gstack["id"]

        # Recompute health
        health_result = post_json(f"{api}/skills/{gstack_id}/health")
        print(f"  Health recomputed: {json.dumps(health_result, indent=4)}")

        # Run clustering
        cluster_result = post_json(f"{api}/skills/{gstack_id}/cluster")
        print(f"  Clustering done: {json.dumps(cluster_result, indent=4)}")

    # Step 7: Show updated dashboard state
    step(7, "Updated dashboard state")
    skills_after = get_json(f"{api}/skills")
    for s in skills_after:
        if s["name"] == "gstack":
            print(f"  gstack:")
            print(f"    Health score: {s.get('health_score', 0):.1f}")
            print(f"    Report count: {s.get('report_count', 0)}")
            print(f"    Top issue:    {s.get('top_issue', 'none')}")
            print(f"    Trend:        {s.get('trend', 'stable')}")
            break

    # Step 8: Show graph data
    if gstack:
        step(8, "Knowledge graph for gstack")
        graph = get_json(f"{api}/skills/{gstack_id}/graph")
        nodes = graph.get("nodes", [])
        edges = graph.get("edges", [])
        print(f"  Graph: {len(nodes)} nodes, {len(edges)} edges\n")
        print("  Nodes:")
        for n in nodes[:10]:
            print(f"    [{n.get('type', '?'):15s}] {n.get('label', '?')}")
        if len(nodes) > 10:
            print(f"    ... and {len(nodes) - 10} more")
        print(f"\n  Edges:")
        for e in edges[:10]:
            print(f"    {e.get('source', '?')[:8]}... --[{e.get('type', '?')}]--> {e.get('target', '?')[:8]}...")
        if len(edges) > 10:
            print(f"    ... and {len(edges) - 10} more")

    # Done
    print(f"\n{'='*60}")
    print("  DEMO COMPLETE")
    print(f"{'='*60}")
    print(f"\n  Open http://localhost:3000 to see the dashboard.")
    print(f"  Click on 'gstack' to see the knowledge graph with the live report.\n")


if __name__ == "__main__":
    main()
