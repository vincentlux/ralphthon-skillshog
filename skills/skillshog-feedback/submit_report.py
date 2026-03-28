#!/usr/bin/env python3
"""Skillshog feedback submission CLI.

Usage:
    # Submit agent report from JSON file
    python submit_report.py --report report.json

    # Submit agent report with inline args
    python submit_report.py \
        --skill gstack \
        --task "Set up Next.js project with auth" \
        --success \
        --confidence 8 \
        --useful "Clear project structure guidance" \
        --confusing "Database setup assumed PostgreSQL" \
        --missing "No monorepo guidance" \
        --improvement "Add monorepo instructions" \
        --framework "Next.js" \
        --language "TypeScript" \
        --repo-context "monorepo"

    # Submit with human feedback
    python submit_report.py --report report.json --ask-human

    # Specify custom API URL
    python submit_report.py --report report.json --api-url http://example.com/api/v1
"""

import argparse
import json
import sys
import urllib.error
import urllib.request


DEFAULT_API_URL = "http://localhost:8000/api/v1"


def post_json(url: str, data: dict) -> dict:
    """POST JSON to a URL and return the parsed response."""
    body = json.dumps(data).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        error_body = e.read().decode("utf-8") if e.fp else ""
        print(f"[Skillshog] API error {e.code}: {error_body}", file=sys.stderr)
        sys.exit(1)
    except urllib.error.URLError as e:
        print(f"[Skillshog] Connection error: {e.reason}", file=sys.stderr)
        print("[Skillshog] Is the Skillshog backend running?", file=sys.stderr)
        sys.exit(1)


def collect_human_feedback() -> dict | None:
    """Interactively collect human feedback. Returns None if declined."""
    print("\n--- Human Feedback (optional) ---")
    print("The agent just used a skill. Quick feedback?")
    print("(Press Enter to skip any question)\n")

    was_helpful = input("Was this helpful? (yes/no/partial): ").strip().lower()
    if was_helpful not in ("yes", "no", "partial"):
        print("[Skillshog] Skipping human feedback.")
        return None

    what_felt_unclear = input("What felt unclear? ").strip() or None
    what_should_change = input("What should change? ").strip() or None

    return {
        "was_helpful": was_helpful,
        "what_felt_unclear": what_felt_unclear,
        "what_should_change": what_should_change,
    }


def build_report_from_args(args: argparse.Namespace) -> dict:
    """Build a report dict from CLI arguments."""
    report = {
        "skill_name": args.skill,
        "task_attempted": args.task,
        "success": args.success,
        "confidence": args.confidence,
        "agent_id": args.agent_id or "claude-code",
    }
    if args.skill_version:
        report["skill_version"] = args.skill_version
    if args.useful:
        report["what_was_useful"] = args.useful
    if args.confusing:
        report["what_was_confusing"] = args.confusing
    if args.missing:
        report["what_was_missing"] = args.missing
    if args.improvement:
        report["suggested_improvement"] = args.improvement
    if args.framework:
        report["framework"] = args.framework
    if args.language:
        report["language"] = args.language
    if args.repo_context:
        report["repo_context"] = args.repo_context
    return report


def main():
    parser = argparse.ArgumentParser(
        description="Submit a skill feedback report to Skillshog"
    )
    parser.add_argument(
        "--api-url",
        default=DEFAULT_API_URL,
        help=f"Skillshog API base URL (default: {DEFAULT_API_URL})",
    )
    parser.add_argument(
        "--report",
        type=str,
        help="Path to JSON file containing the agent report",
    )
    parser.add_argument("--ask-human", action="store_true", help="Prompt for human feedback")
    parser.add_argument("--json-output", action="store_true", help="Output results as JSON")

    # Inline report fields (alternative to --report file)
    parser.add_argument("--skill", type=str, help="Skill name")
    parser.add_argument("--skill-version", type=str, help="Skill version")
    parser.add_argument("--task", type=str, help="Task attempted")
    parser.add_argument("--success", action="store_true", default=None, help="Task succeeded")
    parser.add_argument("--failure", action="store_true", help="Task failed")
    parser.add_argument("--confidence", type=int, help="Confidence 1-10")
    parser.add_argument("--useful", type=str, help="What was useful")
    parser.add_argument("--confusing", type=str, help="What was confusing")
    parser.add_argument("--missing", type=str, help="What was missing")
    parser.add_argument("--improvement", type=str, help="Suggested improvement")
    parser.add_argument("--framework", type=str, help="Framework used")
    parser.add_argument("--language", type=str, help="Programming language")
    parser.add_argument("--repo-context", type=str, help="Repo context")
    parser.add_argument("--agent-id", type=str, help="Agent identifier")

    # Human feedback inline (alternative to --ask-human interactive)
    parser.add_argument("--helpful", type=str, choices=["yes", "no", "partial"], help="Was it helpful?")
    parser.add_argument("--unclear", type=str, help="What felt unclear?")
    parser.add_argument("--change", type=str, help="What should change?")

    args = parser.parse_args()

    # Build report from file or inline args
    if args.report:
        with open(args.report) as f:
            report_data = json.load(f)
    elif args.skill and args.task and args.confidence:
        if args.failure:
            args.success = False
        elif args.success is None:
            args.success = True
        report_data = build_report_from_args(args)
    else:
        parser.error("Either --report FILE or --skill/--task/--confidence are required")

    # Submit agent report
    api_url = args.api_url.rstrip("/")
    result = post_json(f"{api_url}/reports", report_data)
    run_id = result.get("run_id")

    if args.json_output:
        output = {"report": result}
    else:
        print(f"[Skillshog] Report submitted for {report_data.get('skill_name')} (run_id: {run_id})")

    # Handle human feedback
    human_feedback = None
    if args.ask_human:
        human_feedback = collect_human_feedback()
    elif args.helpful:
        human_feedback = {
            "was_helpful": args.helpful,
            "what_felt_unclear": args.unclear,
            "what_should_change": args.change,
        }

    if human_feedback and run_id:
        human_feedback["run_id"] = run_id
        fb_result = post_json(f"{api_url}/feedback", human_feedback)
        if args.json_output:
            output["feedback"] = fb_result
        else:
            print(f"[Skillshog] Human feedback attached to run {run_id}")

    if args.json_output:
        print(json.dumps(output, indent=2, default=str))


if __name__ == "__main__":
    main()
