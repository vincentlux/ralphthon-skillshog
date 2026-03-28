# Skillshog — Build & Run Instructions

## Architecture

- **Backend**: Python FastAPI at `backend/` — async API with SQLAlchemy + PostgreSQL + pgvector
- **Frontend**: Next.js 15 at `frontend/` — TypeScript, Tailwind CSS, App Router

## Backend Setup

```bash
cd backend

# Create virtual environment and install
uv venv .venv && source .venv/bin/activate
uv pip install -e ".[dev]"

# Or with pip
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

# Start PostgreSQL (with pgvector extension)
# Ensure postgresql is running with pgvector installed

# Run migrations
alembic upgrade head

# Start the server
uvicorn app.main:app --reload --port 8000

# Seed the database
curl -X POST http://localhost:8000/api/v1/seed
```

## Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start dev server (proxies /api/* to backend at :8000)
npm run dev
```

## Running Tests

```bash
# Backend tests (uses SQLite, no PostgreSQL required)
cd backend
source .venv/bin/activate
pytest

# Frontend build check
cd frontend
npm run build
```

## API Endpoints

### Ingestion
- `POST /api/v1/reports` — Submit agent self-report
- `POST /api/v1/feedback` — Submit human feedback
- `POST /api/v1/skills` — Register a skill

### Query
- `GET /api/v1/skills` — List skills with summary stats
- `GET /api/v1/skills/{id}` — Skill detail
- `GET /api/v1/skills/{id}/graph` — Knowledge graph
- `GET /api/v1/skills/{id}/themes` — Clustered themes
- `GET /api/v1/skills/{id}/reports` — Agent reports
- `POST /api/v1/skills/{id}/chat` — Chat about a skill

### Intelligence
- `POST /api/v1/skills/{id}/cluster` — Run semantic clustering (embeddings + HDBSCAN)
- `POST /api/v1/skills/{id}/health` — Recompute health score from report data

### Demo
- `POST /api/v1/demo` — Run live demo (submits gstack report + human feedback, recomputes health + clustering)

### Admin
- `POST /api/v1/seed` — Seed database with curated data
- `GET /api/v1/health` — Health check

## Key Learnings
- Tests use SQLite via aiosqlite to avoid PostgreSQL dependency
- Frontend proxies API calls to backend via next.config.ts rewrites
- pgvector columns (embedding, centroid) are nullable for SQLite compatibility in tests
- Seed data uses real skills from skills.sh with gstack as the hero skill
- Embedding pipeline gracefully degrades when SKILLSHOG_OPENAI_API_KEY is not set
- Clustering falls back to heuristic grouping (by framework/success) when no embeddings available
- Report submission auto-computes embeddings (best-effort, non-blocking)
- Health score formula: (success_rate * 60) + (avg_confidence/10 * 40), range 0-100

## Feedback Skill

The feedback skill lives at `skills/skillshog-feedback/`:
- `SKILL.md` — Agent-readable specification for self-reporting after using any skill
- `submit_report.py` — CLI tool for programmatic report submission (supports --report FILE, inline args, --ask-human, --helpful/--unclear/--change)

## Demo Flow

- **One-click (UI)**: "Run Live Demo" button on the home page calls `POST /api/v1/demo`
- **CLI**: `python scripts/demo_flow.py` runs the full pipeline with progress output
- **Manual**: Use `submit_report.py` or raw curl commands per the SKILL.md spec
