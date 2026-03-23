# AI Stock App

An AI-powered stock recommendation web app. Every morning at 6am ET, Claude scans Reddit/WallStreetBets, financial news, and StockTwits to generate daily stock picks with reasoning, confidence scores, and risk ratings. Every evening at 7pm ET it reviews open positions and issues HOLD/SELL/BUY_MORE signals.

A paper portfolio automatically invests $1,000 per AI pick so you can track performance without real money. You can also add your real holdings and get advisory signals on those too.

**Stack:** FastAPI · PostgreSQL · React · Tailwind CSS · Claude claude-opus-4-6
**Hosting:** Railway (backend + frontend + PostgreSQL)

---

## Features

- **Daily AI picks** — 3–7 stock recommendations each morning with reasoning, gain range, confidence score, and risk level (LOW / MEDIUM / HIGH / MEME)
- **Evening signals** — HOLD / SELL / BUY\_MORE per open position, updated nightly
- **Paper portfolio** — auto-invests $1,000 per pick; tracks daily P&L
- **Real portfolio** — add your actual holdings; AI signals are advisory only
- **"What if" simulator** — calculates what a past investment would be worth today
- **Stock charts** — 3-month OHLCV chart per pick (powered by yfinance)
- **History browser** — browse past picks by date or search by ticker
- **Settings** — toggle auto-invest, configure paper investment amount

---

## Developer Setup

### Prerequisites

| Tool | Version | Install |
|------|---------|---------|
| Python | 3.12+ | [python.org](https://www.python.org) |
| uv | latest | `brew install uv` or `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| Node.js | 20+ | [nodejs.org](https://nodejs.org) |
| PostgreSQL | 15+ | `brew install postgresql` or use Railway locally |

### 1. Clone and install

```bash
git clone <repo-url>
cd ai-stock-app
make setup
```

`make setup` will:
- Install Python deps into `backend/.venv` via uv
- Install Node deps in `frontend/node_modules`
- Copy `.env.example` → `backend/.env`

### 2. Fill in credentials

Open `backend/.env` and set your API keys:

```bash
# Required
DATABASE_URL=postgresql://user:pass@localhost:5432/ai_stock_app
ANTHROPIC_API_KEY=sk-ant-...

# Reddit — create an app at https://www.reddit.com/prefs/apps (choose "script")
REDDIT_CLIENT_ID=your_client_id
REDDIT_CLIENT_SECRET=your_client_secret
REDDIT_USER_AGENT=ai-stock-app/1.0 by u/yourusername

# CORS — frontend origin
FRONTEND_URL=http://localhost:5173
```

### 3. Create the database

```bash
# Create a local Postgres database
createdb ai_stock_app

# Apply migrations
make migrate
```

### 4. Run the app

Open two terminals:

```bash
# Terminal 1 — backend (http://localhost:8000)
make dev-backend

# Terminal 2 — frontend (http://localhost:5173)
make dev-frontend
```

The API docs are available at [http://localhost:8000/docs](http://localhost:8000/docs).

### 5. Generate your first picks

With the backend running, trigger a morning run manually:

```bash
make run-morning
```

This calls Claude and populates Today's Picks. It takes ~30 seconds. If it times out, your `ANTHROPIC_API_KEY` may be missing or invalid.

---

## Common Commands

```bash
make setup          # First-time install + .env creation
make dev-backend    # Start FastAPI with hot-reload
make dev-frontend   # Start Vite dev server
make test           # Run all tests
make lint           # Lint backend (ruff) + frontend (ESLint)
make lint-fix       # Auto-fix lint issues
make format         # Format backend code with ruff
make migrate        # Apply pending DB migrations
make run-morning    # Manually trigger morning AI picks
make run-evening    # Manually trigger evening signals
make check          # Lint + test (pre-push sanity check)
make clean          # Remove build artifacts and caches
```

Run `make help` for the full list with descriptions.

---

## Project Structure

```
ai-stock-app/
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI app, router registration
│   │   ├── config.py          # Settings from env (pydantic-settings)
│   │   ├── database.py        # Async SQLAlchemy engine + session
│   │   ├── scheduler.py       # APScheduler — 6am/7pm ET jobs
│   │   ├── models/            # SQLAlchemy ORM models
│   │   ├── routers/           # FastAPI route handlers
│   │   └── services/          # Scrapers, AI engine, job orchestration
│   ├── alembic/               # Database migrations
│   ├── tests/                 # pytest test suite
│   ├── pyproject.toml         # Python deps + ruff config
│   ├── uv.lock                # Locked dependency versions
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── api/               # Axios API client modules
│   │   ├── components/        # React components (tabs, shared, picks, portfolio)
│   │   ├── hooks/             # TanStack Query hooks
│   │   └── types/             # Shared TypeScript interfaces
│   ├── package.json
│   └── Dockerfile
├── .env.example               # Template for backend/.env
├── railway.toml               # Railway deployment config
└── Makefile
```

---

## Deployment (Railway)

1. Create a [Railway](https://railway.app) project and add a **PostgreSQL** plugin
2. Create two services: point `backend/` and `frontend/` to their respective directories
3. Set environment variables in the Railway dashboard:
   - **Backend service:** `DATABASE_URL`, `ANTHROPIC_API_KEY`, `REDDIT_*`, `FRONTEND_URL`
   - **Frontend service (build vars):** `VITE_API_URL=https://your-backend.up.railway.app/api`
4. Deploy — the backend runs `alembic upgrade head` automatically on startup

---

## Environment Variables Reference

| Variable | Required | Description |
|----------|----------|-------------|
| `DATABASE_URL` | ✅ | PostgreSQL connection string |
| `ANTHROPIC_API_KEY` | ✅ | Claude API key |
| `REDDIT_CLIENT_ID` | ✅ | Reddit app client ID |
| `REDDIT_CLIENT_SECRET` | ✅ | Reddit app client secret |
| `REDDIT_USER_AGENT` | — | Defaults to `ai-stock-app/1.0` |
| `FRONTEND_URL` | — | Frontend origin for CORS (default: `http://localhost:5173`) |
| `VITE_API_URL` | ✅ prod | Backend API base URL, baked in at frontend build time |
