# Skillshog — Product Specification

> "Skillshog is PostHog for coding-agent skills."

## One-Line Pitch
Skillshog is an observability platform for coding-agent skills. Agents self-report how real skills perform, humans can add quick feedback, and skill creators get a knowledge graph of what is working, what is breaking, and what to improve next.

## Why This Exists

Skill creators publish skills, but they have zero visibility into how those skills actually perform in the wild. Skillshog closes the feedback loop by capturing structured reports from the agents themselves, optionally augmented with human feedback, and surfacing patterns through semantic clustering and a knowledge graph.

This is not a skill marketplace and not a skill search engine. It is an **observability layer for skills in production**.

## Ralphthon Fit
This project fits **Statement 2: Humanless** because the operational user is the coding agent:
- the agent uses a skill
- the agent self-reports the outcome
- the agent can ask the human for a short opinion
- the agent sends the report to Skillshog

The creator dashboard is the observability UI, but the core workflow is agent-first.

---

## Product Flow

1. A coding agent uses a real skill (e.g. `gstack`).
2. After the run, a feedback skill is triggered automatically.
3. The feedback skill asks the agent for a structured self-report:
   - task attempted
   - skill used
   - success or failure
   - confidence (1-10)
   - what was useful
   - what was confusing
   - what was missing
   - suggested improvement
   - framework/repo context (language, framework, monorepo vs single-repo, etc.)
4. The agent optionally asks the human:
   - was this helpful? (yes/no/partial)
   - what felt unclear? (free text)
   - what should change? (free text)
5. The report is sent to Skillshog via the ingestion API.
6. Skillshog computes embeddings, clusters feedback into semantic themes, and builds a knowledge graph.
7. The skill creator opens the dashboard and sees actionable insights.

---

## Hero Demo Skill

The featured skill for the demo is **gstack** from [garrytan/gstack](https://github.com/garrytan/gstack).

Why gstack:
- Recognizable (Garry Tan)
- Clearly skill/tooling oriented
- Relevant to Ralphthon context
- Makes the demo feel real, not synthetic

The system should also be seeded with other real public skills from [skills.sh](https://skills.sh/) so the dashboard has credible data and multiple cards.

---

## Demo Script

1. Show a coding agent using `gstack` for a task.
2. Show the feedback skill running immediately after.
3. The agent submits a self-report.
4. Add a short human comment.
5. Open Skillshog home page with real skills.
6. Click the `gstack` card.
7. Show the graph with clusters like "great for planning", "too many moving parts", "unclear setup."
8. Click a node and show supporting evidence.
9. Ask the chat: "What should the creator improve first?"

---

## UI Specification

### Home Page
- Grid of square skill cards
- Each card shows:
  - Skill name
  - Health score (0-100, color coded)
  - Number of reports
  - Top issue (most common theme)
  - Trend indicator (improving / stable / declining)
- Use real skills from seed data, not placeholders
- Clean, modern design inspired by PostHog

### Skill Detail Page
- **Left/center**: Interactive knowledge graph centered on the selected skill
- **Right**: Detail panel + chat assistant

**Graph behavior**:
- Shows semantic theme nodes: "unclear setup", "missing examples", "works well in Next.js", "fails in monorepos", "useful for planning", "confusing output format"
- When the creator clicks a node, the right panel updates with:
  - AI summary of the theme
  - Linked agent reports
  - Linked human comments
  - Evidence quotes
  - Suggested fix

**Chat assistant** can answer:
- "What do agents dislike most about this skill?"
- "What contexts does this skill work best in?"
- "What changed this week?"
- "What should I improve first?"
- "Show me evidence for this theme"

---

## Knowledge Graph Schema

### Nodes
| Type | Description |
|------|-------------|
| Skill | A registered skill (e.g. gstack) |
| Run | A single execution of a skill by an agent |
| AgentReport | Structured self-report from the agent |
| HumanFeedback | Optional human feedback attached to a run |
| Theme | Semantically clustered topic (e.g. "unclear setup") |
| Framework | Technology context (e.g. Next.js, Django) |
| RepoContext | Repository characteristics (monorepo, small project, etc.) |
| FailureMode | Recurring failure pattern |
| SuggestedFix | Agent or human suggested improvement |

### Edges
| Edge | From → To |
|------|-----------|
| used_in | Skill → Run |
| reported_by | Run → AgentReport |
| has_feedback | Run → HumanFeedback |
| mentions | AgentReport → Theme |
| similar_to | Theme → Theme |
| fails_on | Skill → Framework |
| works_well_for | Skill → Framework |
| suggests_fix_for | SuggestedFix → Theme |

### UX Rule
Do **not** show raw users as major nodes. Show semantic themes first. Show raw reports/comments in the right panel on click.

---

## Agent Report Schema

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
  "agent_id": "claude-code-v1",
  "timestamp": "2026-03-28T12:00:00Z"
}
```

## Human Feedback Schema

```json
{
  "run_id": "uuid",
  "was_helpful": "partial",
  "what_felt_unclear": "The output included too many files at once",
  "what_should_change": "Break the setup into smaller steps",
  "timestamp": "2026-03-28T12:05:00Z"
}
```

---

## API Endpoints

### Ingestion
- `POST /api/v1/reports` — Submit an agent report
- `POST /api/v1/feedback` — Submit human feedback for a run
- `POST /api/v1/skills` — Register or update a skill

### Query
- `GET /api/v1/skills` — List all skills with summary stats
- `GET /api/v1/skills/{skill_id}` — Get skill detail with graph data
- `GET /api/v1/skills/{skill_id}/graph` — Get knowledge graph for a skill
- `GET /api/v1/skills/{skill_id}/themes` — Get clustered themes for a skill
- `GET /api/v1/skills/{skill_id}/reports` — Get agent reports for a skill
- `POST /api/v1/skills/{skill_id}/chat` — Chat with the AI assistant about a skill

### Admin / Seed
- `POST /api/v1/seed` — Trigger seed data ingestion
- `GET /api/v1/health` — Health check

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python, FastAPI, async |
| Database | PostgreSQL + pgvector |
| Embeddings | OpenAI text-embedding-3-small |
| Clustering | HDBSCAN or K-means over embeddings |
| Graph engine | NetworkX (backend), stored as adjacency in DB |
| Frontend | Next.js 14+, TypeScript, Tailwind CSS, shadcn/ui |
| Graph viz | D3.js force-directed graph or react-force-graph |
| Chat | Vercel AI SDK with streaming |
| LLM for chat | OpenAI GPT-4o or Claude |

---

## MVP Scope

### In Scope
- Skill catalog ingestion from public sources (skills.sh, gstack)
- Feedback skill schema and agent self-reporting
- Optional human feedback capture
- Backend ingestion API (FastAPI)
- Semantic clustering into themes (embeddings + clustering)
- Knowledge graph construction and querying
- Home page with skill cards
- Skill detail page with interactive graph
- Right-side chat assistant over selected skill/subgraph
- Seed data from real public skills

### Out of Scope
- Publishing marketplace
- Authentication / auth
- Teams or organizations
- Arbitrary graph editing
- Social features
- Billing

---

## Seed Data Strategy

1. Scrape/curate skill metadata from [skills.sh](https://skills.sh/)
2. Include [garrytan/gstack](https://github.com/garrytan/gstack) as the hero skill
3. Generate realistic agent reports for each seeded skill (varied success rates, frameworks, feedback)
4. Generate some human feedback entries
5. Pre-compute themes and graph for seeded data
6. The hero demo report for gstack should be generated live during the demo flow
