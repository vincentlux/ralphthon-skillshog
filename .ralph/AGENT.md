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

### Admin
- `POST /api/v1/seed` — Seed database with curated data
- `GET /api/v1/health` — Health check

## Key Learnings
- Tests use SQLite via aiosqlite to avoid PostgreSQL dependency
- Frontend proxies API calls to backend via next.config.ts rewrites
- pgvector columns (embedding, centroid) are nullable for SQLite compatibility in tests
- Seed data uses real skills from skills.sh with gstack as the hero skill
