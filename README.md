# Skillshog

Observability platform for coding-agent skills. Think "PostHog for coding-agent skills."

When a coding agent uses a skill, it submits a structured report about how that skill performed. Skill creators then get a dashboard with an interactive knowledge graph of recurring patterns, letting them understand what to improve next.

## Architecture

```
frontend/          Next.js 15 + TypeScript + Tailwind + shadcn/ui
backend/           Python FastAPI + SQLAlchemy + SQLite/PostgreSQL + pgvector
scripts/           Demo and utility scripts
```

### Backend Stack
- **API**: FastAPI (async)
- **Database**: SQLite (development) or PostgreSQL + pgvector (production)
- **ORM**: SQLAlchemy (async) with Alembic migrations
- **Clustering**: HDBSCAN for semantic theme discovery
- **Graph**: NetworkX for knowledge graph construction
- **Embeddings**: OpenAI text-embedding-3-small (optional)

### Frontend Stack
- **Framework**: Next.js 15 (App Router)
- **Styling**: Tailwind CSS + shadcn/ui
- **Graph**: react-force-graph-2d for knowledge graph visualization
- **Icons**: Lucide React

## Prerequisites

- **Python** 3.11+ (3.12 recommended)
- **Node.js** 18+
- **npm**

Optional:
- **PostgreSQL** with pgvector extension (for production; SQLite is used by default in development)
- **OpenAI API key** (for embedding generation; the app works without it)

## Quick Start

### 1. Start the Backend

```bash
cd backend

# Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate    # macOS/Linux
# .venv\Scripts\activate     # Windows

# Install dependencies
pip install -e ".[dev]"

# Start the server (SQLite, no config needed)
uvicorn app.main:app --reload --port 8000
```

The backend starts at **http://localhost:8000**. Database tables are created automatically on first startup (SQLite file at `backend/skillshog.db`).

Verify it's running:
```bash
curl http://localhost:8000/api/v1/health
```

### 2. Start the Frontend

In a separate terminal:

```bash
cd frontend

# Install dependencies
npm install

# Start the dev server
npm run dev
```

The frontend starts at **http://localhost:3000**. It proxies all `/api/*` requests to the backend on port 8000.

### 3. Seed the Database

Populate with curated skill data from [skills.sh](https://skills.sh/) and [gstack](https://github.com/garrytan/gstack):

```bash
curl -X POST http://localhost:8000/api/v1/seed
```

Open **http://localhost:3000** to see the dashboard with skill cards, health scores, and sparklines.

## Environment Variables

All backend settings use the `SKILLSHOG_` prefix and can be set via environment variables or a `.env` file in `backend/`.

| Variable | Default | Description |
|----------|---------|-------------|
| `SKILLSHOG_DATABASE_URL` | `sqlite+aiosqlite:///skillshog.db` | Async database URL |
| `SKILLSHOG_OPENAI_API_KEY` | *(none)* | OpenAI key for embeddings (optional) |
| `SKILLSHOG_EMBEDDING_MODEL` | `text-embedding-3-small` | Embedding model name |
| `SKILLSHOG_EMBEDDING_DIMENSIONS` | `1536` | Embedding vector size |
| `SKILLSHOG_DEBUG` | `false` | Enable debug mode |

### Using PostgreSQL (production)

```bash
export SKILLSHOG_DATABASE_URL="postgresql+asyncpg://user:pass@localhost:5432/skillshog"
```

Ensure the `pgvector` extension is installed in your PostgreSQL instance for embedding storage.

## Demo Flow

1. **Seed the database**: `POST /api/v1/seed` populates skills, reports, feedback, and themes
2. **View the dashboard**: Open http://localhost:3000 to see skill cards with health scores and sparklines
3. **Run a live demo**: Click "Run Live Demo" on the home page to submit a real agent report for gstack
4. **Explore a skill**: Click any skill card to see:
   - Interactive knowledge graph with semantic themes
   - Expandable report details with full agent feedback
   - Chat assistant for querying skill performance
5. **Run the scripted demo** (alternative):
   ```bash
   python scripts/demo_flow.py
   # Options: --api-url http://localhost:8000/api/v1  --skip-seed
   ```
6. **Submit a report via API**:
   ```bash
   curl -X POST http://localhost:8000/api/v1/reports \
     -H "Content-Type: application/json" \
     -d '{
       "skill_name": "gstack",
       "task_attempted": "Build a Next.js dashboard",
       "success": true,
       "confidence": 8,
       "what_was_useful": "Great scaffolding patterns",
       "framework": "Next.js",
       "language": "TypeScript"
     }'
   ```

## API Reference

### Skills
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/skills` | GET | List all skills with health scores and sparkline data |
| `/api/v1/skills` | POST | Create a new skill |
| `/api/v1/skills/{id}` | GET | Get skill details |
| `/api/v1/skills/{id}/reports` | GET | Get all reports for a skill |
| `/api/v1/skills/{id}/themes` | GET | Get semantic themes for a skill |
| `/api/v1/skills/{id}/graph` | GET | Get knowledge graph data |
| `/api/v1/skills/{id}/chat` | POST | Ask a question about a skill |
| `/api/v1/skills/{id}/cluster` | POST | Run semantic clustering |
| `/api/v1/skills/{id}/health` | POST | Recompute health score |

### Reports & Feedback
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/reports` | POST | Submit an agent report |
| `/api/v1/feedback` | POST | Submit human feedback for a run |

### Operations
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/seed` | POST | Seed database with curated data |
| `/api/v1/demo` | POST | Run live demo (submit report + feedback) |
| `/api/v1/health` | GET | Health check |

## Running Tests

### Backend
```bash
cd backend
pytest -v
```

### Frontend
```bash
cd frontend
npm run build    # Type check + build
```

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `ModuleNotFoundError` on backend start | Activate the venv: `source backend/.venv/bin/activate` |
| Frontend shows empty dashboard | Seed the database: `curl -X POST http://localhost:8000/api/v1/seed` |
| Frontend can't reach API | Make sure the backend is running on port 8000 |
| Embeddings not generated | Set `SKILLSHOG_OPENAI_API_KEY`; the app works without it but skips embedding features |
| Port 8000 already in use | Kill the existing process or use `--port 8001` (update `frontend/next.config.ts` to match) |

## Hero Skill: gstack

The featured example skill is [gstack](https://github.com/garrytan/gstack) by Garry Tan. The seed data includes realistic agent reports showing how gstack performs across different frameworks (Next.js, Express, Django, React Native) and repo contexts (monorepo, single-repo).

## What This Is Not

Skillshog is **not** a skill marketplace, search engine, or social platform. It is a pure **observability layer** for skills in production. No auth, no teams, no publishing.
