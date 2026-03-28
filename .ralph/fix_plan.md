# Skillshog Fix Plan

## Phase 1: Foundation (High Priority)
- [x] Initialize Python backend with FastAPI, pyproject.toml, and project structure (backend/)
- [x] Initialize Next.js frontend with TypeScript, Tailwind, shadcn/ui (frontend/)
- [x] Define SQLAlchemy models: Skill, Run, AgentReport, HumanFeedback, Theme
- [x] Set up PostgreSQL with pgvector extension and Alembic migrations
- [x] Implement ingestion API: POST /api/v1/reports, POST /api/v1/feedback, POST /api/v1/skills
- [x] Implement query API: GET /api/v1/skills, GET /api/v1/skills/{id}
- [x] Create seed data script with real skills from skills.sh and gstack as hero skill
- [x] Generate realistic agent reports and human feedback for seeded skills

## Phase 2: Intelligence Layer (High Priority)
- [x] Implement embedding pipeline: compute OpenAI embeddings for agent report text fields
- [x] Implement semantic clustering: group report embeddings into themes using HDBSCAN
- [x] Build knowledge graph construction: create nodes and edges from reports/themes/skills
- [x] Implement graph query API: GET /api/v1/skills/{id}/graph, GET /api/v1/skills/{id}/themes
- [x] Compute skill health scores from report data (success rate, confidence, trend)

## Phase 3: Frontend — Home Page (Medium Priority)
- [x] Build home page layout with grid of square skill cards
- [x] Implement skill card component: name, health score, report count, top issue, trend
- [x] Connect home page to GET /api/v1/skills API
- [x] Style with Tailwind/shadcn for clean PostHog-inspired aesthetic

## Phase 4: Frontend — Skill Detail Page (Medium Priority)
- [x] Build skill detail page layout: graph (left/center) + detail panel (right)
- [x] Implement interactive knowledge graph visualization with D3.js or react-force-graph
- [x] Implement node click behavior: update right panel with theme summary, linked reports, evidence
- [x] Build right-side chat interface with streaming responses
- [x] Implement chat API: POST /api/v1/skills/{id}/chat with LLM-powered answers
- [x] Connect graph to backend graph data API

## Phase 5: Feedback Skill & Demo Flow (Medium Priority)
- [x] Create the feedback skill specification (SKILL.md for agent self-reporting)
- [x] Implement the feedback skill that collects structured agent reports
- [x] Build optional human feedback capture flow
- [x] Implement live demo flow: agent uses gstack → feedback skill runs → report submitted → dashboard updates

## Phase 6: Polish & Demo Readiness (Low Priority)
- [ ] Add report detail views accessible from the right panel
- [ ] Implement trend calculations and sparkline indicators on skill cards
- [ ] Add loading states, error handling, and empty states across the UI
- [ ] Write README with setup instructions, demo script, and architecture overview
- [ ] End-to-end test: full flow from agent report submission to dashboard visualization

## Completed
- [x] Project initialization
- [x] Define project scope and specification (.ralph/specs/skillshog.md)
- [x] Phase 1: Full backend (FastAPI + SQLAlchemy + Alembic + seed data + tests)
- [x] Phase 2: Intelligence layer (embeddings, clustering, health scores, graph APIs)
- [x] Phase 3: Home page with skill cards grid
- [x] Phase 4: Skill detail page with knowledge graph + chat
- [x] Phase 5: Feedback skill (SKILL.md + CLI tool + human feedback + demo flow + /demo API)

## Notes
- Hero skill is gstack (garrytan/gstack) — always use it as the primary example
- Seed data should come from real public skills (skills.sh), not synthetic placeholders
- No auth, no teams, no marketplace — this is pure observability MVP
- Graph UX: show semantic themes as primary nodes, not raw users
- The demo must include at least one live agent report, not just static seeded data
- Backend tests use SQLite (no PostgreSQL needed for CI)
- Canvas-based graph with force simulation (no external graph lib dependency)
