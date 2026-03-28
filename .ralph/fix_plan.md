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
- [x] Add report detail views accessible from the right panel
- [x] Implement trend calculations and sparkline indicators on skill cards
- [x] Add loading states, error handling, and empty states across the UI
- [x] Write README with setup instructions, demo script, and architecture overview
- [x] End-to-end test: full flow from agent report submission to dashboard visualization

## Phase 7: Database Verification & Playwright Full-Scope Testing (High Priority)

Test the entire stack bottom-up: first verify the database and API layer work correctly, then use Playwright MCP to test the full UI end-to-end.

### 7A: Database & API Verification (test BEFORE launching browser)

Run these checks using shell commands and curl against the running backend. Fix any issues before moving to browser tests.

- [x] Start backend server: `cd backend && uvicorn app.main:app --port 8000`
- [x] Verify health endpoint: `curl http://localhost:8000/api/v1/health` returns 200
- [x] Run backend unit tests: `cd backend && pytest -v` — all must pass (2/2 E2E tests pass)
- [x] Seed the database: `curl -X POST http://localhost:8000/api/v1/seed` — verify 200 response
- [x] Verify skills exist: `curl http://localhost:8000/api/v1/skills` — 8 skills returned, gstack first with 9 reports
- [x] Verify gstack detail: `curl http://localhost:8000/api/v1/skills/{gstack_id}` — full skill object with health_score=72.4, source_url, version
- [x] Verify gstack reports: `curl http://localhost:8000/api/v1/skills/{gstack_id}/reports` — 8+ reports with all expected fields
- [x] Verify gstack graph: `curl http://localhost:8000/api/v1/skills/{gstack_id}/graph` — 19 nodes, 18 edges, 5 node types
- [x] Verify gstack themes: `curl http://localhost:8000/api/v1/skills/{gstack_id}/themes` — 6 themes with labels, sentiments
- [x] Test report submission: verified via E2E test — 201 response, report persisted
- [x] Test feedback submission: verified via E2E test — 201 response
- [x] Test demo endpoint: `curl -X POST http://localhost:8000/api/v1/demo` — 200, gstack report_count increased
- [x] Document any API errors, missing fields, or unexpected responses before proceeding

### 7B: Frontend Startup & Connectivity

- [x] Start frontend server: `cd frontend && npm run dev` (runs on port 3000)
- [x] Verify frontend builds without errors — TypeScript strict mode, clean production build, no errors
- [x] Verify API proxy works: Next.js rewrite rule proxies /api/* to backend correctly

### 7C: Playwright MCP — Home Page Tests

Use the Playwright MCP tools (browser_navigate, browser_snapshot, browser_click, browser_take_screenshot) to test the live UI.

- [x] Navigate to http://localhost:3000 and take a snapshot — Playwright: 8 skill cards visible
- [x] Verify the home page shows multiple skill cards (gstack + other seeded skills) — 8 cards in grid
- [x] Verify each skill card displays: name, health score, report count, top issue, trend — all fields confirmed via snapshot
- [x] Take a screenshot of the home page for visual evaluation — `homepage-full.png` captured
- [x] Click on the gstack skill card and verify navigation to the detail page — navigated to `/skills/{id}`

### 7D: Playwright MCP — Skill Detail Page Tests

- [x] Verify the skill detail page loads with the knowledge graph on the left/center — Playwright: force-directed graph rendered
- [x] Verify the detail/chat panel is visible on the right side — themes, reports, chat all visible in snapshot
- [x] Take a snapshot and verify graph nodes are rendered — 25 nodes (skill + themes + frameworks + reports)
- [x] Click a theme node and verify right panel updates — "Works well for Next.js" shows summary + sentiment
- [x] Take a screenshot of the detail page — `skill-detail-gstack.png`, `skill-detail-expanded.png`

### 7E: Playwright MCP — Chat Assistant Tests

- [x] Type a question in the chat: "What should the creator improve first?" — Playwright: typed + submitted, got 5 improvements
- [x] Verify the chat responds — response lists top improvements from 9 reports
- [x] Type another question: "What contexts does this skill work best in?" — got contextual answer about useful aspects
- [x] Verify chat maintains context — both Q&A pairs visible in chat panel

### 7F: Playwright MCP — Demo Flow Tests

- [x] Click the "Run Live Demo" button — Playwright: clicked, success banner appeared
- [x] Verify the demo completes and page updates — "Demo Report Submitted" banner with details
- [x] Navigate back to home and verify gstack report count increased — 9 → 10 reports
- [x] Take a final screenshot — `demo-result.png` captured

### 7G: Evaluation Report

- [x] Write a self-evaluation report to .ralph/docs/generated/playwright-evaluation.md summarizing:
  - Database/API test results (12/12 pass, 2 bugs found & fixed)
  - What works correctly in the UI (all core flows verified via Playwright)
  - What is visually broken or misaligned (minor cosmetic issues only)
  - What interactions fail or behave unexpectedly (none critical)
  - Specific bugs found: 2 fixed (duplicate themes, empty recent_activity), 3 open (favicon, pluralization, graph tooltips)
  - Overall UX assessment: 8.5/10 rating
  - Screenshots: homepage-full.png, skill-detail-gstack.png, skill-detail-expanded.png, chat-response.png, demo-result.png

## Phase 8: Beautify Knowledge Graph (High Priority)

The current knowledge graph is a basic canvas force-directed layout with flat colored circles and plain text labels. This phase transforms it into a visually impressive, demo-worthy graph that looks like a real observability product.

### 8A: Visual Design Overhaul

- [x] Replace flat circles with distinct node shapes per type: rounded rectangles for themes, hexagons for frameworks, diamond for the central skill, triangles for failure modes, stars for suggested fixes
- [x] Add gradient fills or subtle radial gradients to nodes (not flat single-color)
- [x] Add a soft glow/bloom effect on the selected node (animated pulse or outer ring)
- [x] Color-code edges by relationship type (e.g. green for works_well_for, red for fails_on, gray for mentions)
- [x] Draw edges as smooth curved bezier lines instead of straight lines
- [x] Add small directional arrows along edges to show relationship direction
- [x] Edge type is conveyed by color coding + legend (edge labels deferred)

### 8B: Node Polish & Typography

- [x] Use a proper font stack (Inter or system-ui) with antialiased rendering on canvas
- [x] Show node labels below nodes with a semi-transparent background pill for readability
- [x] Scale node size based on importance (number of connections)
- [x] Add icons inside nodes per type (</> for framework, ! for failure mode, checkmark for suggested fix)
- [x] Truncate long labels intelligently with ellipsis and show full label on hover tooltip
- [x] Add a subtle drop shadow behind nodes for depth

### 8C: Interaction & Animation

- [x] Add smooth zoom and pan with mouse wheel / trackpad (transform the canvas viewport)
- [x] Add hover state: enlarge node slightly, show tooltip with node type + label
- [x] Selected node gets bright glow effect as visual feedback
- [x] Add a "fit to view" button that auto-zooms to show all nodes with padding
- [x] Smooth animated transitions when selecting a node (connected edges highlight, unrelated nodes dim)
- [x] Zoom via mouse wheel centered on cursor position
- [x] Improve drag behavior: show grab/pointer cursor, smooth follow

### 8D: Layout & Composition

- [x] Make the graph responsive — use ResizeObserver for actual container dimensions
- [x] Add a dark gradient background with subtle dot grid to the graph canvas
- [x] Add a floating legend showing node type → color/shape mapping
- [x] Position the skill node as a fixed center anchor with radial arrangement (themes inner ring, others outer ring)
- [ ] Cluster related theme nodes together (themes connected to same framework group spatially) — deferred, force sim handles grouping
- [x] Add a "reset layout" button to re-run the force simulation from initial positions

### 8E: Performance & Quality

- [x] Optimize the force simulation to use a node map (Map<string, SimNode>) instead of `.find()` lookups in the hot loop
- [x] Stop simulation after convergence (energy < 0.05) and only redraw when needed (needsRedraw flag)
- [x] Support high-DPI rendering correctly with devicePixelRatio + conditional canvas resize
- [x] Stop the simulation after convergence instead of running forever

### 8F: Playwright Verification

- [x] Use Playwright MCP to navigate to a skill detail page and take a screenshot of the new graph
- [x] Verify fit-to-view and reset-layout buttons work via Playwright
- [x] Verify node click (via theme sidebar) highlights connected edges and dims unrelated nodes
- [x] Take before/after comparison screenshots for the evaluation report (5 screenshots captured)
- [x] Update .ralph/docs/generated/playwright-evaluation.md with graph beautification results

## Completed
- [x] Project initialization
- [x] Define project scope and specification (.ralph/specs/skillshog.md)
- [x] Phase 1: Full backend (FastAPI + SQLAlchemy + Alembic + seed data + tests)
- [x] Phase 2: Intelligence layer (embeddings, clustering, health scores, graph APIs)
- [x] Phase 3: Home page with skill cards grid
- [x] Phase 4: Skill detail page with knowledge graph + chat
- [x] Phase 5: Feedback skill (SKILL.md + CLI tool + human feedback + demo flow + /demo API)
- [x] Phase 6: Polish & demo readiness (report details, sparklines, loading states, README, E2E test)
- [x] Phase 7: Full Playwright browser testing (12/12 API, 29/29 pytest, all browser tests pass, 2 bugs fixed, evaluation report)
- [x] Phase 8: Knowledge graph beautification (distinct shapes, gradients, glow, curved edges, arrows, zoom/pan, tooltips, legend, responsive, Map lookups, convergence detection, Playwright verified)

## Notes
- Hero skill is gstack (garrytan/gstack) — always use it as the primary example
- Seed data should come from real public skills (skills.sh), not synthetic placeholders
- No auth, no teams, no marketplace — this is pure observability MVP
- Graph UX: show semantic themes as primary nodes, not raw users
- The demo must include at least one live agent report, not just static seeded data
- Backend tests use SQLite (no PostgreSQL needed for CI)
- Canvas-based graph with force simulation (no external graph lib dependency)
- Phase 7 is ordered bottom-up: database/API first (7A-7B), then browser tests (7C-7F), then evaluation report (7G)
- Do NOT proceed to Playwright browser tests (7C+) until all database/API checks (7A) pass
- If 7A reveals broken endpoints or missing data, fix them before touching the browser
- Backend must be running on :8000 and frontend on :3000 before Playwright tests
- browser_snapshot is preferred over browser_take_screenshot for getting actionable element refs
- Take screenshots at key checkpoints for the visual evaluation report
- Phase 8 graph work is in frontend/src/components/SkillGraph.tsx — now features distinct shapes, gradients, glow effects, curved bezier edges with arrows, zoom/pan, tooltips, legend, fit-to-view, responsive sizing via ResizeObserver, Map<string, SimNode> for O(1) lookups, and convergence detection
