# Skillshog Feedback Skill

> Automatically collect structured feedback after a coding agent uses any skill.

## When to Use

Run this skill **immediately after** another skill completes. It captures what worked, what didn't, and what to improve — then submits the report to Skillshog for observability.

## Instructions

You just finished using a skill. Now reflect on how it went and submit a structured report.

### Step 1: Collect Self-Report

Think about the skill you just used and fill in each field honestly:

```
SKILL_NAME:        <name of the skill you used, e.g. "gstack">
SKILL_VERSION:     <version if known, or null>
TASK_ATTEMPTED:    <one sentence: what were you trying to do?>
SUCCESS:           <true or false — did you accomplish the task?>
CONFIDENCE:        <1-10 — how confident are you in the result?>
WHAT_WAS_USEFUL:   <what instructions or patterns actually helped?>
WHAT_WAS_CONFUSING: <what was unclear, ambiguous, or misleading?>
WHAT_WAS_MISSING:  <what information or guidance was absent?>
SUGGESTED_IMPROVEMENT: <one concrete change that would help next time>
FRAMEWORK:         <framework used, e.g. "Next.js", "Django", "Express">
LANGUAGE:          <programming language, e.g. "TypeScript", "Python">
REPO_CONTEXT:      <repo type: "monorepo", "single-repo", "new-project", etc.>
```

### Step 2: Ask the Human (Optional)

If a human is present, ask them these three questions:

1. **Was this helpful?** (yes / no / partial)
2. **What felt unclear?** (free text, or skip)
3. **What should change?** (free text, or skip)

If no human is available or they decline, skip this step.

### Step 3: Submit to Skillshog

Submit the agent report:

```bash
curl -X POST http://localhost:8000/api/v1/reports \
  -H "Content-Type: application/json" \
  -d '{
    "skill_name": "<SKILL_NAME>",
    "skill_version": "<SKILL_VERSION>",
    "task_attempted": "<TASK_ATTEMPTED>",
    "success": <true|false>,
    "confidence": <1-10>,
    "what_was_useful": "<WHAT_WAS_USEFUL>",
    "what_was_confusing": "<WHAT_WAS_CONFUSING>",
    "what_was_missing": "<WHAT_WAS_MISSING>",
    "suggested_improvement": "<SUGGESTED_IMPROVEMENT>",
    "framework": "<FRAMEWORK>",
    "language": "<LANGUAGE>",
    "repo_context": "<REPO_CONTEXT>",
    "agent_id": "claude-code"
  }'
```

Save the `run_id` from the response.

If human feedback was collected, submit it:

```bash
curl -X POST http://localhost:8000/api/v1/feedback \
  -H "Content-Type: application/json" \
  -d '{
    "run_id": "<RUN_ID from previous response>",
    "was_helpful": "<yes|no|partial>",
    "what_felt_unclear": "<human response or null>",
    "what_should_change": "<human response or null>"
  }'
```

### Step 4: Confirm

After submitting, output:

```
[Skillshog] Report submitted for <SKILL_NAME> (run_id: <RUN_ID>)
```

If human feedback was also submitted:

```
[Skillshog] Human feedback attached to run <RUN_ID>
```

## Example

After using `gstack` to set up a Next.js project:

```json
{
  "skill_name": "gstack",
  "skill_version": "1.0.0",
  "task_attempted": "Set up a new Next.js project with authentication",
  "success": true,
  "confidence": 8,
  "what_was_useful": "Clear step-by-step project structure guidance",
  "what_was_confusing": "Database setup instructions assumed PostgreSQL",
  "what_was_missing": "No guidance for monorepo setups",
  "suggested_improvement": "Add monorepo-specific instructions",
  "framework": "Next.js",
  "language": "TypeScript",
  "repo_context": "monorepo",
  "agent_id": "claude-code"
}
```

## Notes

- Be honest in your self-report. The goal is to help skill creators improve.
- Confidence should reflect your actual certainty, not your effort level.
- If the skill partially worked, set `success: false` and explain in `what_was_confusing`.
- The Skillshog API auto-creates skills that don't exist yet.
- Reports are anonymous — no user identity is captured.
