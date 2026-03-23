# AI Stock App Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a full-stack AI-powered stock recommendation web app with paper trading, real portfolio tracking, twice-daily Claude-powered picks from news/WSB/StockTwits, and searchable recommendation history.

**Architecture:** FastAPI monolith (Python) with APScheduler for 6am/7pm ET jobs and PostgreSQL for all persistence; mobile-responsive React+Vite+Tailwind frontend with four tabs (Today's Picks, Portfolio, History, Settings).

**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy 2.0 async, Alembic, APScheduler, praw, feedparser, newspaper4k, yfinance, anthropic SDK; React 18, TypeScript, Vite, Tailwind CSS, Recharts, TanStack Query, date-fns

**Environment variables required:**
- `DATABASE_URL` — PostgreSQL connection string (Railway provides this)
- `ANTHROPIC_API_KEY` — Claude API key
- `REDDIT_CLIENT_ID`, `REDDIT_CLIENT_SECRET`, `REDDIT_USER_AGENT` — Reddit app credentials (create at reddit.com/prefs/apps)
- `FRONTEND_URL` — frontend origin for CORS (e.g., `https://your-app.up.railway.app`)

---

## File Structure

```
backend/
  app/
    __init__.py
    main.py                   # FastAPI app, lifespan, router registration
    config.py                 # Settings from env vars (pydantic-settings)
    database.py               # Async engine, session factory, Base
    scheduler.py              # APScheduler instance + job registration
    models/
      __init__.py
      recommendation.py       # Recommendation ORM model
      portfolio.py            # PaperPortfolio, RealPortfolio ORM models
      signal.py               # SellSignal ORM model
      snapshot.py             # PortfolioSnapshot ORM model
      settings.py             # AppSetting ORM model
    routers/
      __init__.py
      recommendations.py      # GET/POST /api/recommendations/*
      portfolio.py            # GET/POST/DELETE /api/portfolio/*
      signals.py              # GET /api/signals/latest
      charts.py               # GET /api/chart/{ticker}, /api/simulate/{ticker}
      scheduler.py            # GET /api/scheduler/status
    services/
      __init__.py
      stock_data.py           # yfinance wrapper: prices, history, OHLCV
      scraper_reddit.py       # praw: WSB hot posts → ticker mentions + sentiment
      scraper_news.py         # feedparser + newspaper4k: RSS → ticker mentions
      scraper_stocktwits.py   # StockTwits REST API → ticker sentiment
      ai_engine.py            # Claude API: build prompts, parse structured output
      morning_job.py          # Orchestrate morning run end-to-end
      evening_job.py          # Orchestrate evening run end-to-end
  tests/
    conftest.py               # DB fixtures, test app, async session
    test_stock_data.py
    test_scraper_reddit.py
    test_scraper_news.py
    test_scraper_stocktwits.py
    test_ai_engine.py
    test_morning_job.py
    test_evening_job.py
    test_router_recommendations.py
    test_router_portfolio.py
    test_router_signals.py
    test_router_charts.py
  alembic/
    alembic.ini
    env.py
    versions/
  requirements.txt
  Dockerfile

frontend/
  src/
    main.tsx
    App.tsx
    api/
      client.ts               # axios base instance
      recommendations.ts
      portfolio.ts
      signals.ts
      charts.ts
      settings.ts
    components/
      Layout.tsx              # Top nav (desktop) + bottom nav (mobile), tab routing
      tabs/
        TodaysPicks.tsx
        Portfolio.tsx
        History.tsx
        Settings.tsx
      picks/
        PickCard.tsx          # Expandable pick card
        PickChart.tsx         # Recharts OHLCV chart inside pick card
        SimulatorWidget.tsx   # "What if $1000 X months ago" calculator
      portfolio/
        PaperPortfolio.tsx
        RealPortfolio.tsx
        AddHoldingForm.tsx
        PositionRow.tsx
      history/
        HistoryCalendar.tsx
        TickerSearch.tsx
        HistoryPickList.tsx
      shared/
        RiskBadge.tsx         # LOW/MEDIUM/HIGH/MEME colored badge
        SignalBadge.tsx       # HOLD/SELL/BUY_MORE colored badge
        StockChart.tsx        # Shared Recharts wrapper
    hooks/
      useRecommendations.ts
      usePortfolio.ts
      useSignals.ts
    theme.ts                  # Color tokens: background, accent, gains, losses
  index.html
  vite.config.ts
  tailwind.config.ts
  package.json
  Dockerfile

railway.toml                  # Railway multi-service config
.env.example
```

---

## Phase 1: Backend Foundation

### Task 1: Initialize backend project

**Files:**
- Create: `backend/requirements.txt`
- Create: `backend/app/__init__.py`, `backend/app/config.py`
- Create: `backend/tests/conftest.py`

- [ ] **Step 1: Create backend directory and requirements**

```
backend/requirements.txt:
fastapi==0.115.0
uvicorn[standard]==0.30.6
sqlalchemy[asyncio]==2.0.36
asyncpg==0.30.0
alembic==1.13.3
pydantic-settings==2.5.2
apscheduler==3.10.4
praw==7.7.1
feedparser==6.0.11
newspaper4k==0.9.3.1
yfinance==0.2.44
anthropic==0.40.0
httpx==0.27.2
pytest==8.3.3
pytest-asyncio==0.24.0
pytest-mock==3.14.0
```

- [ ] **Step 2: Create config.py**

```python
# backend/app/config.py
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str
    anthropic_api_key: str
    reddit_client_id: str = ""
    reddit_client_secret: str = ""
    reddit_user_agent: str = "ai-stock-app/1.0"
    frontend_url: str = "http://localhost:5173"
    paper_investment_amount: int = 1000

    class Config:
        env_file = ".env"

settings = Settings()
```

- [ ] **Step 3: Create database.py**

```python
# backend/app/database.py
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase
from .config import settings

# Railway provides DATABASE_URL with postgres:// — asyncpg needs postgresql+asyncpg://
_url = settings.database_url.replace("postgres://", "postgresql+asyncpg://", 1)
if "postgresql+asyncpg" not in _url:
    _url = _url.replace("postgresql://", "postgresql+asyncpg://", 1)

engine = create_async_engine(_url, echo=False)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)

class Base(DeclarativeBase):
    pass

async def get_db() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        yield session

async def init_db():
    """Create all tables (used in tests; production uses Alembic)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
```

- [ ] **Step 4: Create test conftest.py**

```python
# backend/tests/conftest.py
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from app.database import Base, get_db
from app.main import app

TEST_DB_URL = "sqlite+aiosqlite:///./test.db"

@pytest_asyncio.fixture
async def db_session():
    engine = create_async_engine(TEST_DB_URL)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with session_factory() as session:
        yield session
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()

@pytest_asyncio.fixture
async def client(db_session):
    async def override_get_db():
        yield db_session
    app.dependency_overrides[get_db] = override_get_db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()
```

Also add to requirements.txt: `aiosqlite==0.20.0`

- [ ] **Step 5: Verify imports work**

```bash
cd backend && pip install -r requirements.txt
python -c "from app.config import settings; print('config ok')"
```

Expected: `config ok` (will warn about missing env vars — that's fine, test env sets them)

- [ ] **Step 6: Commit**

```bash
git add backend/
git commit -m "feat: initialize backend project structure and config"
```

---

### Task 2: Database models

**Files:**
- Create: `backend/app/models/recommendation.py`
- Create: `backend/app/models/portfolio.py`
- Create: `backend/app/models/signal.py`
- Create: `backend/app/models/snapshot.py`
- Create: `backend/app/models/settings.py`
- Create: `backend/app/models/__init__.py`

- [ ] **Step 1: Write failing test for models**

```python
# backend/tests/test_models.py
import pytest
from datetime import date
from app.models.recommendation import Recommendation, RiskLevel
from app.models.portfolio import PaperPosition, RealPosition, PositionStatus
from app.models.signal import SellSignal, SignalType, PortfolioType
from app.models.snapshot import PortfolioSnapshot
from app.models.settings import AppSetting

def test_recommendation_model_fields():
    r = Recommendation(
        date=date.today(), ticker="NVDA", risk_level=RiskLevel.LOW,
        reasoning="test", gain_range_min=8.0, gain_range_max=15.0,
        confidence=8, data_sources={"reddit": 0.6, "news": 0.4}
    )
    assert r.ticker == "NVDA"
    assert r.risk_level == RiskLevel.LOW

def test_paper_position_model_fields():
    p = PaperPosition(ticker="NVDA", entry_date=date.today(),
                      entry_price=500.0, shares=2.0)
    assert p.status == PositionStatus.OPEN
```

- [ ] **Step 2: Run test — expect ImportError**

```bash
cd backend && pytest tests/test_models.py -v
```

Expected: `ImportError` (modules don't exist yet)

- [ ] **Step 3: Create models**

```python
# backend/app/models/recommendation.py
import uuid, enum
from datetime import date, datetime
from sqlalchemy import String, Float, Integer, Date, DateTime, Text, Enum as SAEnum
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base

class RiskLevel(str, enum.Enum):
    LOW = "LOW"; MEDIUM = "MEDIUM"; HIGH = "HIGH"; MEME = "MEME"

class Recommendation(Base):
    __tablename__ = "recommendations"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    ticker: Mapped[str] = mapped_column(String(10), nullable=False, index=True)
    risk_level: Mapped[RiskLevel] = mapped_column(SAEnum(RiskLevel, name="risklevel"))
    reasoning: Mapped[str] = mapped_column(Text)
    gain_range_min: Mapped[float] = mapped_column(Float)
    gain_range_max: Mapped[float] = mapped_column(Float)
    confidence: Mapped[int] = mapped_column(Integer)
    data_sources: Mapped[dict] = mapped_column(JSONB, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
```

```python
# backend/app/models/portfolio.py
import uuid, enum
from datetime import date
from sqlalchemy import String, Float, Date, Text, Enum as SAEnum, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base

class PositionStatus(str, enum.Enum):
    OPEN = "OPEN"; CLOSED = "CLOSED"

class PaperPosition(Base):
    __tablename__ = "paper_portfolio"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    ticker: Mapped[str] = mapped_column(String(10), nullable=False, index=True)
    entry_date: Mapped[date] = mapped_column(Date, nullable=False)
    entry_price: Mapped[float] = mapped_column(Float, nullable=False)
    shares: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[PositionStatus] = mapped_column(SAEnum(PositionStatus, name="positionstatus"), default=PositionStatus.OPEN)
    close_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    close_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    recommendation_id: Mapped[str | None] = mapped_column(String, ForeignKey("recommendations.id"), nullable=True)

class RealPosition(Base):
    __tablename__ = "real_portfolio"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    ticker: Mapped[str] = mapped_column(String(10), nullable=False, index=True)
    amount_invested: Mapped[float] = mapped_column(Float, nullable=False)
    entry_price: Mapped[float] = mapped_column(Float, nullable=False)
    shares: Mapped[float] = mapped_column(Float, nullable=False)
    entry_date: Mapped[date] = mapped_column(Date, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
```

```python
# backend/app/models/signal.py
import uuid, enum
from datetime import date
from sqlalchemy import String, Text, Date, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base

class SignalType(str, enum.Enum):
    HOLD = "HOLD"; SELL = "SELL"; BUY_MORE = "BUY_MORE"

class PortfolioType(str, enum.Enum):
    PAPER = "paper"; REAL = "real"

class SellSignal(Base):
    __tablename__ = "sell_signals"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    ticker: Mapped[str] = mapped_column(String(10), nullable=False, index=True)
    portfolio_type: Mapped[PortfolioType] = mapped_column(SAEnum(PortfolioType, name="portfoliotype"))
    position_id: Mapped[str] = mapped_column(String, nullable=False)
    signal: Mapped[SignalType] = mapped_column(SAEnum(SignalType, name="signaltype"))
    reasoning: Mapped[str] = mapped_column(Text)
```

```python
# backend/app/models/snapshot.py
import uuid
from datetime import date
from sqlalchemy import String, Float, Date, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base
from app.models.signal import PortfolioType

class PortfolioSnapshot(Base):
    __tablename__ = "portfolio_snapshots"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    portfolio_type: Mapped[PortfolioType] = mapped_column(SAEnum(PortfolioType, name="portfoliotype", create_constraint=False))
    ticker: Mapped[str] = mapped_column(String(10), nullable=False)
    current_price: Mapped[float] = mapped_column(Float)
    gain_loss_dollars: Mapped[float] = mapped_column(Float)
    gain_loss_pct: Mapped[float] = mapped_column(Float)
```

```python
# backend/app/models/settings.py
from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base

class AppSetting(Base):
    __tablename__ = "app_settings"
    key: Mapped[str] = mapped_column(String, primary_key=True)
    value: Mapped[str] = mapped_column(Text, nullable=False)
```

```python
# backend/app/models/__init__.py
from .recommendation import Recommendation, RiskLevel
from .portfolio import PaperPosition, RealPosition, PositionStatus
from .signal import SellSignal, SignalType, PortfolioType
from .snapshot import PortfolioSnapshot
from .settings import AppSetting
```

- [ ] **Step 4: Run test — expect pass**

```bash
cd backend && pytest tests/test_models.py -v
```

Expected: 2 passed

- [ ] **Step 5: Commit**

```bash
git add backend/
git commit -m "feat: add SQLAlchemy models for all DB tables"
```

---

### Task 3: FastAPI app + Alembic

**Files:**
- Create: `backend/app/main.py`
- Create: `backend/alembic/` (via alembic init)

- [ ] **Step 1: Create main.py**

```python
# backend/app/main.py
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .config import settings
from .database import init_db

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    # Scheduler started here in Task 12
    yield

app = FastAPI(title="AI Stock App", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
async def health():
    return {"status": "ok"}
```

- [ ] **Step 2: Write health check test**

```python
# backend/tests/test_health.py
import pytest

@pytest.mark.asyncio
async def test_health(client):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
```

- [ ] **Step 3: Run test**

```bash
cd backend && pytest tests/test_health.py -v
```

Expected: 1 passed

- [ ] **Step 4: Initialize Alembic**

```bash
cd backend && alembic init alembic
```

Edit `alembic/env.py` — replace the `target_metadata = None` line and add async support:

```python
# In alembic/env.py, add near top:
import asyncio
from app.database import Base
from app.models import *  # noqa: ensures all models are registered
from app.config import settings

target_metadata = Base.metadata

# Replace run_migrations_online() with:
def run_migrations_online():
    from sqlalchemy.ext.asyncio import create_async_engine
    _url = settings.database_url.replace("postgres://", "postgresql+asyncpg://", 1)
    connectable = create_async_engine(_url)

    async def do_run():
        async with connectable.connect() as connection:
            await connection.run_sync(do_run_migrations)
        await connectable.dispose()

    def do_run_migrations(connection):
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()

    asyncio.run(do_run())
```

- [ ] **Step 5: Generate initial migration**

```bash
cd backend && alembic revision --autogenerate -m "initial schema"
```

Expected: creates `alembic/versions/xxxx_initial_schema.py`

- [ ] **Step 6: Commit**

```bash
git add backend/
git commit -m "feat: add FastAPI app, health endpoint, and Alembic migrations"
```

---

## Phase 2: Data Services

### Task 4: Stock data service (yfinance)

**Files:**
- Create: `backend/app/services/stock_data.py`
- Create: `backend/tests/test_stock_data.py`

- [ ] **Step 1: Write failing tests**

```python
# backend/tests/test_stock_data.py
import pytest
from unittest.mock import patch, MagicMock
import pandas as pd
from app.services.stock_data import get_current_price, get_ohlcv, get_historical_return

@patch("app.services.stock_data.yf.Ticker")
def test_get_current_price(mock_ticker):
    mock_ticker.return_value.fast_info.last_price = 150.25
    price = get_current_price("AAPL")
    assert price == 150.25

@patch("app.services.stock_data.yf.download")
def test_get_ohlcv(mock_download):
    mock_download.return_value = pd.DataFrame({
        "Open": [100.0], "High": [105.0], "Low": [99.0],
        "Close": [103.0], "Volume": [1000000]
    }, index=pd.to_datetime(["2024-01-01"]))
    result = get_ohlcv("AAPL", period="1mo")
    assert len(result) == 1
    assert result[0]["close"] == 103.0

@patch("app.services.stock_data.yf.download")
def test_get_historical_return(mock_download):
    mock_download.return_value = pd.DataFrame({
        "Close": [100.0, 150.0]
    }, index=pd.to_datetime(["2024-01-01", "2024-07-01"]))
    result = get_historical_return("AAPL", months=6, amount=1000)
    assert result["gain_dollars"] == pytest.approx(500.0)
    assert result["gain_pct"] == pytest.approx(50.0)
```

- [ ] **Step 2: Run — expect ImportError**

```bash
cd backend && pytest tests/test_stock_data.py -v
```

- [ ] **Step 3: Implement stock_data.py**

```python
# backend/app/services/stock_data.py
import yfinance as yf
from datetime import date, timedelta
from typing import Any

def get_current_price(ticker: str) -> float:
    t = yf.Ticker(ticker)
    return float(t.fast_info.last_price)

def get_ohlcv(ticker: str, period: str = "3mo") -> list[dict[str, Any]]:
    df = yf.download(ticker, period=period, auto_adjust=True, progress=False)
    if df.empty:
        return []
    records = []
    for idx, row in df.iterrows():
        records.append({
            "date": idx.strftime("%Y-%m-%d"),
            "open": round(float(row["Open"]), 2),
            "high": round(float(row["High"]), 2),
            "low": round(float(row["Low"]), 2),
            "close": round(float(row["Close"]), 2),
            "volume": int(row["Volume"]),
        })
    return records

def get_historical_return(ticker: str, months: int, amount: float) -> dict[str, Any]:
    end = date.today()
    start = end - timedelta(days=months * 30)
    df = yf.download(ticker, start=start.isoformat(), end=end.isoformat(),
                     auto_adjust=True, progress=False)
    if df.empty or len(df) < 2:
        return {"error": "insufficient data"}
    entry_price = float(df["Close"].iloc[0])
    current_price = float(df["Close"].iloc[-1])
    shares = amount / entry_price
    current_value = shares * current_price
    gain_dollars = current_value - amount
    gain_pct = (gain_dollars / amount) * 100
    return {
        "ticker": ticker, "months": months, "amount": amount,
        "entry_price": round(entry_price, 2),
        "current_price": round(current_price, 2),
        "current_value": round(current_value, 2),
        "gain_dollars": round(gain_dollars, 2),
        "gain_pct": round(gain_pct, 2),
    }
```

- [ ] **Step 4: Run tests**

```bash
cd backend && pytest tests/test_stock_data.py -v
```

Expected: 3 passed

- [ ] **Step 5: Commit**

```bash
git add backend/
git commit -m "feat: add yfinance stock data service"
```

---

### Task 5: Reddit / WSB scraper

**Files:**
- Create: `backend/app/services/scraper_reddit.py`
- Create: `backend/tests/test_scraper_reddit.py`

- [ ] **Step 1: Write failing tests**

```python
# backend/tests/test_scraper_reddit.py
import pytest
from unittest.mock import patch, MagicMock
from app.services.scraper_reddit import scrape_wsb, extract_tickers

def test_extract_tickers():
    text = "I'm buying NVDA and AAPL calls. $GME to the moon! Also looking at MSFT."
    tickers = extract_tickers(text)
    assert "NVDA" in tickers
    assert "AAPL" in tickers
    assert "GME" in tickers
    assert "MSFT" in tickers

def test_extract_tickers_filters_common_words():
    text = "THE CEO said IT was A good day FOR the stock"
    tickers = extract_tickers(text)
    # Common English words should not be treated as tickers
    assert "THE" not in tickers
    assert "FOR" not in tickers
    assert "CEO" not in tickers  # Not a real ticker

@patch("app.services.scraper_reddit.praw.Reddit")
def test_scrape_wsb_returns_ticker_scores(mock_reddit_class):
    mock_reddit = MagicMock()
    mock_reddit_class.return_value = mock_reddit
    mock_sub = MagicMock()
    mock_reddit.subreddit.return_value = mock_sub

    post = MagicMock()
    post.title = "NVDA is going to moon, buying calls"
    post.selftext = "NVDA has great earnings, also looking at AMD"
    post.score = 1000
    post.num_comments = 200
    mock_sub.hot.return_value = [post]

    result = scrape_wsb()
    assert "NVDA" in result
    assert result["NVDA"]["mention_count"] >= 2
    assert result["NVDA"]["sentiment_score"] >= 0
```

- [ ] **Step 2: Run — expect ImportError**

```bash
cd backend && pytest tests/test_scraper_reddit.py -v
```

- [ ] **Step 3: Implement scraper_reddit.py**

```python
# backend/app/services/scraper_reddit.py
import re
import praw
from app.config import settings

# Known common English words that look like tickers — filtered out
_STOPWORDS = {
    "A", "I", "AM", "AN", "AS", "AT", "BE", "BY", "DO", "GO", "HE", "IF",
    "IN", "IS", "IT", "ME", "MY", "NO", "OF", "OK", "ON", "OR", "SO", "TO",
    "UP", "US", "WE", "ALL", "AND", "ARE", "BUT", "CAN", "CEO", "CTO", "CFO",
    "DID", "ETF", "EPS", "FOR", "GET", "GOT", "HAD", "HAS", "HIM", "HIS",
    "HOW", "ITS", "LET", "NEW", "NOT", "NOW", "OLD", "ONE", "OUR", "OUT",
    "PUT", "SAY", "SHE", "THE", "TOO", "TWO", "WAS", "WHO", "WHY", "YET",
    "YOU", "YOLO", "DD", "WSB", "IMO", "LOL", "TBH", "FYI", "OP", "OG",
    "ATH", "ATL", "YTD", "IPO", "SPY", "QQQ", "IWM", "VIX", "SPAC",
}

_TICKER_RE = re.compile(r'\b\$?([A-Z]{2,5})\b')

def extract_tickers(text: str) -> list[str]:
    """Extract potential stock tickers from text."""
    matches = _TICKER_RE.findall(text)
    return [m for m in matches if m not in _STOPWORDS]

def _sentiment_from_score(score: int, num_comments: int) -> float:
    """Normalize Reddit post engagement to 0-1 sentiment score."""
    return min(1.0, (score + num_comments * 2) / 5000)

def scrape_wsb(limit: int = 100) -> dict[str, dict]:
    """
    Scrape WSB hot posts and return ticker mention data.
    Returns: {TICKER: {mention_count, sentiment_score, posts}}
    """
    reddit = praw.Reddit(
        client_id=settings.reddit_client_id,
        client_secret=settings.reddit_client_secret,
        user_agent=settings.reddit_user_agent,
    )
    results: dict[str, dict] = {}
    for post in reddit.subreddit("wallstreetbets").hot(limit=limit):
        tickers = extract_tickers(post.title + " " + (post.selftext or ""))
        sentiment = _sentiment_from_score(post.score, post.num_comments)
        for ticker in set(tickers):
            if ticker not in results:
                results[ticker] = {"mention_count": 0, "sentiment_score": 0.0, "posts": []}
            results[ticker]["mention_count"] += 1
            results[ticker]["sentiment_score"] = max(results[ticker]["sentiment_score"], sentiment)
            results[ticker]["posts"].append(post.title[:100])
    return results
```

- [ ] **Step 4: Run tests**

```bash
cd backend && pytest tests/test_scraper_reddit.py -v
```

Expected: 3 passed

- [ ] **Step 5: Commit**

```bash
git add backend/
git commit -m "feat: add Reddit/WSB scraper with ticker extraction"
```

---

### Task 6: News + StockTwits scrapers

**Files:**
- Create: `backend/app/services/scraper_news.py`
- Create: `backend/app/services/scraper_stocktwits.py`
- Create: `backend/tests/test_scraper_news.py`
- Create: `backend/tests/test_scraper_stocktwits.py`

- [ ] **Step 1: Write failing tests**

```python
# backend/tests/test_scraper_news.py
from unittest.mock import patch, MagicMock
from app.services.scraper_news import scrape_news

@patch("app.services.scraper_news.feedparser.parse")
def test_scrape_news_extracts_tickers(mock_parse):
    mock_parse.return_value = MagicMock(entries=[
        MagicMock(title="NVIDIA stock surges on AI demand", summary="NVDA up 5%"),
        MagicMock(title="Apple earnings beat expectations", summary="AAPL reports record revenue"),
    ])
    result = scrape_news()
    assert "NVDA" in result or "NVIDIA" in result or any("NVDA" in k for k in result)
```

```python
# backend/tests/test_scraper_stocktwits.py
from unittest.mock import patch
from app.services.scraper_stocktwits import get_stocktwits_sentiment

@patch("app.services.scraper_stocktwits.httpx.get")
def test_get_stocktwits_sentiment(mock_get):
    mock_get.return_value.json.return_value = {
        "symbol": {"symbol": "NVDA", "watchlist_count": 50000},
        "messages": [
            {"body": "NVDA to the moon!", "entities": {"sentiment": {"basic": "Bullish"}}},
            {"body": "Selling NVDA here", "entities": {"sentiment": {"basic": "Bearish"}}},
        ]
    }
    mock_get.return_value.status_code = 200
    result = get_stocktwits_sentiment("NVDA")
    assert result["ticker"] == "NVDA"
    assert "bullish_count" in result
    assert result["bullish_count"] == 1
```

- [ ] **Step 2: Implement scraper_news.py**

```python
# backend/app/services/scraper_news.py
import feedparser
from app.services.scraper_reddit import extract_tickers

NEWS_FEEDS = [
    "https://finance.yahoo.com/news/rssindex",
    "https://feeds.marketwatch.com/marketwatch/topstories/",
    "https://feeds.reuters.com/reuters/businessNews",
]

def scrape_news() -> dict[str, dict]:
    """Scrape financial news RSS feeds and extract ticker mentions."""
    results: dict[str, dict] = {}
    for feed_url in NEWS_FEEDS:
        try:
            feed = feedparser.parse(feed_url)
            for entry in feed.entries[:30]:
                text = getattr(entry, "title", "") + " " + getattr(entry, "summary", "")
                tickers = extract_tickers(text)
                for ticker in set(tickers):
                    if ticker not in results:
                        results[ticker] = {"mention_count": 0, "headlines": []}
                    results[ticker]["mention_count"] += 1
                    results[ticker]["headlines"].append(getattr(entry, "title", "")[:120])
        except Exception:
            continue
    return results
```

- [ ] **Step 3: Implement scraper_stocktwits.py**

```python
# backend/app/services/scraper_stocktwits.py
import httpx

def get_stocktwits_sentiment(ticker: str) -> dict:
    """Fetch sentiment data for a ticker from StockTwits (no auth required)."""
    try:
        url = f"https://api.stocktwits.com/api/2/streams/symbol/{ticker}.json"
        resp = httpx.get(url, timeout=10)
        data = resp.json()
        messages = data.get("messages", [])
        bullish = sum(1 for m in messages
                      if m.get("entities", {}).get("sentiment", {}).get("basic") == "Bullish")
        bearish = sum(1 for m in messages
                      if m.get("entities", {}).get("sentiment", {}).get("basic") == "Bearish")
        watchlist_count = data.get("symbol", {}).get("watchlist_count", 0)
        return {
            "ticker": ticker,
            "bullish_count": bullish,
            "bearish_count": bearish,
            "total_messages": len(messages),
            "watchlist_count": watchlist_count,
            "sentiment_score": bullish / max(1, bullish + bearish),
        }
    except Exception:
        return {"ticker": ticker, "bullish_count": 0, "bearish_count": 0,
                "total_messages": 0, "watchlist_count": 0, "sentiment_score": 0.5}
```

- [ ] **Step 4: Run tests**

```bash
cd backend && pytest tests/test_scraper_news.py tests/test_scraper_stocktwits.py -v
```

Expected: 2 passed

- [ ] **Step 5: Commit**

```bash
git add backend/
git commit -m "feat: add news RSS and StockTwits scrapers"
```

---

## Phase 3: AI Engine

### Task 7: Claude AI engine

**Files:**
- Create: `backend/app/services/ai_engine.py`
- Create: `backend/tests/test_ai_engine.py`

- [ ] **Step 1: Write failing tests**

```python
# backend/tests/test_ai_engine.py
import pytest
from unittest.mock import patch, MagicMock
from app.services.ai_engine import (
    build_morning_prompt, parse_morning_response,
    build_evening_prompt, parse_evening_response,
)

def test_build_morning_prompt_includes_tickers():
    scraped = {"NVDA": {"mention_count": 50, "sentiment_score": 0.8}}
    existing_paper = ["GME"]
    prompt = build_morning_prompt(scraped, existing_paper, [])
    assert "NVDA" in prompt
    assert "GME" in prompt

def test_parse_morning_response_valid_json():
    raw = '''[
      {"ticker": "NVDA", "risk_level": "LOW", "reasoning": "Strong AI demand",
       "gain_range_min": 8.0, "gain_range_max": 15.0, "confidence": 8,
       "data_sources": {"reddit": 0.6, "news": 0.4}}
    ]'''
    picks = parse_morning_response(raw)
    assert len(picks) == 1
    assert picks[0]["ticker"] == "NVDA"
    assert picks[0]["confidence"] == 8

def test_parse_morning_response_extracts_json_from_prose():
    raw = 'Here are my picks:\n```json\n[{"ticker":"AAPL","risk_level":"LOW","reasoning":"test","gain_range_min":5.0,"gain_range_max":10.0,"confidence":7,"data_sources":{}}]\n```'
    picks = parse_morning_response(raw)
    assert picks[0]["ticker"] == "AAPL"

def test_parse_evening_response_valid():
    raw = '[{"position_id":"abc","ticker":"NVDA","signal":"HOLD","reasoning":"Still bullish"}]'
    signals = parse_evening_response(raw)
    assert signals[0]["signal"] == "HOLD"
```

- [ ] **Step 2: Run — expect ImportError**

```bash
cd backend && pytest tests/test_ai_engine.py -v
```

- [ ] **Step 3: Implement ai_engine.py**

```python
# backend/app/services/ai_engine.py
import json
import re
import anthropic
from app.config import settings

_client = None

def _get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    return _client

def build_morning_prompt(
    scraped_data: dict,
    existing_paper_tickers: list[str],
    existing_real_tickers: list[str],
) -> str:
    top_tickers = sorted(scraped_data.items(),
                         key=lambda x: x[1].get("mention_count", 0), reverse=True)[:30]
    ticker_lines = []
    for ticker, data in top_tickers:
        ticker_lines.append(
            f"- {ticker}: {data.get('mention_count', 0)} mentions, "
            f"sentiment={data.get('sentiment_score', 0):.2f}"
        )
    paper_str = ", ".join(existing_paper_tickers) or "none"
    real_str = ", ".join(existing_real_tickers) or "none"

    return f"""You are a stock analyst AI. Analyze the following data from Reddit/WSB, financial news, and StockTwits and give your top 3-7 stock picks for today.

TICKER SENTIMENT DATA (ranked by mentions):
{chr(10).join(ticker_lines)}

EXISTING PAPER PORTFOLIO (avoid re-recommending unless very high conviction): {paper_str}
USER'S REAL HOLDINGS (for context): {real_str}

Respond ONLY with a valid JSON array. Each element must have exactly these fields:
- ticker (string, uppercase)
- risk_level (one of: "LOW", "MEDIUM", "HIGH", "MEME")
- reasoning (string, 2-3 sentences citing specific data sources)
- gain_range_min (number, percent)
- gain_range_max (number, percent)
- confidence (integer 1-10)
- data_sources (object with keys like "reddit", "news", "stocktwits" and float values 0-1 summing to 1)

Example: [{{"ticker":"NVDA","risk_level":"LOW","reasoning":"...","gain_range_min":8.0,"gain_range_max":15.0,"confidence":8,"data_sources":{{"reddit":0.6,"news":0.4}}}}]"""

def _extract_json(text: str) -> str:
    """Extract JSON from response that may contain prose."""
    # Try fenced code block first
    match = re.search(r'```(?:json)?\s*([\s\S]+?)\s*```', text)
    if match:
        return match.group(1)
    # Try finding array directly
    match = re.search(r'\[[\s\S]+\]', text)
    if match:
        return match.group(0)
    return text

def parse_morning_response(raw: str) -> list[dict]:
    return json.loads(_extract_json(raw))

def build_evening_prompt(positions: list[dict], news_summary: str) -> str:
    pos_lines = []
    for p in positions:
        pos_lines.append(
            f"- {p['ticker']} ({p['portfolio_type']}): entry=${p['entry_price']:.2f}, "
            f"current=${p['current_price']:.2f}, id={p['position_id']}"
        )
    return f"""You are a portfolio manager AI. Review these open positions and today's market context.

OPEN POSITIONS:
{chr(10).join(pos_lines)}

TODAY'S NEWS SUMMARY:
{news_summary[:2000]}

For each position, output a HOLD, SELL, or BUY_MORE signal.
Respond ONLY with a valid JSON array. Each element must have:
- position_id (string, from the list above)
- ticker (string)
- signal (one of: "HOLD", "SELL", "BUY_MORE")
- reasoning (string, 1-2 sentences)"""

def parse_evening_response(raw: str) -> list[dict]:
    return json.loads(_extract_json(raw))

def call_claude(prompt: str) -> str:
    client = _get_client()
    message = client.messages.create(
        model="claude-opus-4-6",
        max_tokens=4096,
        messages=[{"role": "user", "content": prompt}],
    )
    return message.content[0].text
```

- [ ] **Step 4: Run tests**

```bash
cd backend && pytest tests/test_ai_engine.py -v
```

Expected: 4 passed

- [ ] **Step 5: Commit**

```bash
git add backend/
git commit -m "feat: add Claude AI engine with prompt builders and response parsers"
```

---

### Task 8: Morning and evening job orchestration

**Files:**
- Create: `backend/app/services/morning_job.py`
- Create: `backend/app/services/evening_job.py`
- Create: `backend/tests/test_morning_job.py`

- [ ] **Step 1: Write failing tests**

```python
# backend/tests/test_morning_job.py
import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from datetime import date

@pytest.mark.asyncio
@patch("app.services.morning_job.scrape_wsb")
@patch("app.services.morning_job.scrape_news")
@patch("app.services.morning_job.call_claude")
@patch("app.services.morning_job.parse_morning_response")
async def test_morning_job_saves_recommendations(
    mock_parse, mock_claude, mock_news, mock_wsb, db_session
):
    mock_wsb.return_value = {"NVDA": {"mention_count": 50, "sentiment_score": 0.8}}
    mock_news.return_value = {"NVDA": {"mention_count": 10, "headlines": []}}
    mock_claude.return_value = "[]"
    mock_parse.return_value = [{
        "ticker": "NVDA", "risk_level": "LOW",
        "reasoning": "Strong AI narrative", "gain_range_min": 8.0,
        "gain_range_max": 15.0, "confidence": 8,
        "data_sources": {"reddit": 0.7, "news": 0.3}
    }]
    from app.services.morning_job import run_morning_job
    await run_morning_job(db_session)

    from sqlalchemy import select
    from app.models.recommendation import Recommendation
    result = await db_session.execute(select(Recommendation))
    recs = result.scalars().all()
    assert len(recs) == 1
    assert recs[0].ticker == "NVDA"
```

- [ ] **Step 2: Implement morning_job.py**

```python
# backend/app/services/morning_job.py
from datetime import date
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete

from app.models.recommendation import Recommendation, RiskLevel
from app.models.portfolio import PaperPosition, PositionStatus, RealPosition
from app.models.settings import AppSetting
from app.services.scraper_reddit import scrape_wsb
from app.services.scraper_news import scrape_news
from app.services.scraper_stocktwits import get_stocktwits_sentiment
from app.services.stock_data import get_current_price
from app.services.ai_engine import build_morning_prompt, call_claude, parse_morning_response

async def run_morning_job(db: AsyncSession) -> list[Recommendation]:
    today = date.today()

    # Delete existing picks for today (idempotent)
    await db.execute(delete(Recommendation).where(Recommendation.date == today))

    # Fetch existing portfolio tickers
    paper_result = await db.execute(
        select(PaperPosition.ticker).where(PaperPosition.status == PositionStatus.OPEN))
    paper_tickers = list(paper_result.scalars().all())

    real_result = await db.execute(select(RealPosition.ticker))
    real_tickers = list(real_result.scalars().all())

    # Scrape data sources
    wsb_data = scrape_wsb()
    news_data = scrape_news()

    # Merge scraped data
    all_tickers = set(wsb_data.keys()) | set(news_data.keys())
    merged: dict = {}
    for ticker in all_tickers:
        merged[ticker] = {
            "mention_count": wsb_data.get(ticker, {}).get("mention_count", 0)
                           + news_data.get(ticker, {}).get("mention_count", 0),
            "sentiment_score": max(
                wsb_data.get(ticker, {}).get("sentiment_score", 0),
                news_data.get(ticker, {}).get("sentiment_score", 0),
            ),
        }

    # Call Claude
    prompt = build_morning_prompt(merged, paper_tickers, real_tickers)
    raw_response = call_claude(prompt)
    picks = parse_morning_response(raw_response)

    # Persist recommendations
    recs = []
    for pick in picks:
        rec = Recommendation(
            date=today,
            ticker=pick["ticker"].upper(),
            risk_level=RiskLevel(pick["risk_level"]),
            reasoning=pick["reasoning"],
            gain_range_min=pick["gain_range_min"],
            gain_range_max=pick["gain_range_max"],
            confidence=pick["confidence"],
            data_sources=pick.get("data_sources", {}),
        )
        db.add(rec)
        recs.append(rec)

    # Auto-invest if setting enabled
    setting_result = await db.execute(
        select(AppSetting).where(AppSetting.key == "auto_invest"))
    setting = setting_result.scalar_one_or_none()
    auto_invest = setting is None or setting.value == "true"

    if auto_invest:
        amount_result = await db.execute(
            select(AppSetting).where(AppSetting.key == "paper_investment_amount"))
        amount_setting = amount_result.scalar_one_or_none()
        amount = float(amount_setting.value) if amount_setting else 1000.0

        for rec in recs:
            try:
                price = get_current_price(rec.ticker)
                position = PaperPosition(
                    ticker=rec.ticker, entry_date=today,
                    entry_price=price, shares=round(amount / price, 6),
                    recommendation_id=rec.id,
                )
                db.add(position)
            except Exception:
                pass  # Skip if price fetch fails

    await db.commit()
    return recs
```

- [ ] **Step 3: Implement evening_job.py**

```python
# backend/app/services/evening_job.py
from datetime import date
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete

from app.models.portfolio import PaperPosition, PositionStatus, RealPosition
from app.models.signal import SellSignal, SignalType, PortfolioType
from app.models.snapshot import PortfolioSnapshot
from app.services.stock_data import get_current_price
from app.services.scraper_news import scrape_news
from app.services.ai_engine import build_evening_prompt, call_claude, parse_evening_response

async def run_evening_job(db: AsyncSession) -> None:
    today = date.today()

    # Delete existing signals for today (idempotent)
    await db.execute(delete(SellSignal).where(SellSignal.date == today))

    # Collect open positions with current prices
    paper_result = await db.execute(
        select(PaperPosition).where(PaperPosition.status == PositionStatus.OPEN))
    paper_positions = paper_result.scalars().all()

    real_result = await db.execute(select(RealPosition))
    real_positions = real_result.scalars().all()

    positions_for_claude = []
    price_cache: dict[str, float] = {}

    all_positions = [(p, PortfolioType.PAPER) for p in paper_positions] + \
                    [(p, PortfolioType.REAL) for p in real_positions]

    for pos, ptype in all_positions:
        try:
            if pos.ticker not in price_cache:
                price_cache[pos.ticker] = get_current_price(pos.ticker)
            current_price = price_cache[pos.ticker]
            positions_for_claude.append({
                "position_id": pos.id, "ticker": pos.ticker,
                "portfolio_type": ptype.value,
                "entry_price": pos.entry_price, "current_price": current_price,
            })
        except Exception:
            pass

    if not positions_for_claude:
        return

    # Get news summary for context
    news = scrape_news()
    news_summary = "\n".join(
        f"{ticker}: {data['mention_count']} mentions"
        for ticker, data in list(news.items())[:20]
    )

    # Call Claude for signals
    prompt = build_evening_prompt(positions_for_claude, news_summary)
    raw = call_claude(prompt)
    signals = parse_evening_response(raw)

    # Persist signals + auto-close paper positions on SELL
    for sig_data in signals:
        signal = SellSignal(
            date=today, ticker=sig_data["ticker"],
            portfolio_type=PortfolioType.PAPER if any(
                p["position_id"] == sig_data["position_id"] and p["portfolio_type"] == "paper"
                for p in positions_for_claude
            ) else PortfolioType.REAL,
            position_id=sig_data["position_id"],
            signal=SignalType(sig_data["signal"]),
            reasoning=sig_data["reasoning"],
        )
        db.add(signal)

        # Auto-close paper positions on SELL
        if signal.signal == SignalType.SELL and signal.portfolio_type == PortfolioType.PAPER:
            paper_pos = next((p for p in paper_positions if p.id == sig_data["position_id"]), None)
            if paper_pos:
                paper_pos.status = PositionStatus.CLOSED
                paper_pos.close_date = today
                paper_pos.close_price = price_cache.get(paper_pos.ticker, paper_pos.entry_price)

    # Daily snapshots
    for pos, ptype in all_positions:
        current_price = price_cache.get(pos.ticker)
        if not current_price:
            continue
        gain_dollars = (current_price - pos.entry_price) * pos.shares
        gain_pct = ((current_price - pos.entry_price) / pos.entry_price) * 100
        snapshot = PortfolioSnapshot(
            date=today, portfolio_type=ptype, ticker=pos.ticker,
            current_price=current_price, gain_loss_dollars=round(gain_dollars, 2),
            gain_loss_pct=round(gain_pct, 2),
        )
        db.add(snapshot)

    await db.commit()
```

- [ ] **Step 4: Run tests**

```bash
cd backend && pytest tests/test_morning_job.py -v
```

Expected: 1 passed

- [ ] **Step 5: Commit**

```bash
git add backend/
git commit -m "feat: add morning and evening job orchestration"
```

---

### Task 9: APScheduler setup

**Files:**
- Create: `backend/app/scheduler.py`
- Modify: `backend/app/main.py`

- [ ] **Step 1: Implement scheduler.py**

```python
# backend/app/scheduler.py
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from app.database import AsyncSessionLocal
from app.services.morning_job import run_morning_job
from app.services.evening_job import run_evening_job

scheduler = AsyncIOScheduler(timezone="America/New_York")

_last_morning: dict = {"status": "never", "ran_at": None}
_last_evening: dict = {"status": "never", "ran_at": None}

async def _morning_wrapper():
    from datetime import datetime
    _last_morning["ran_at"] = datetime.now().isoformat()
    try:
        async with AsyncSessionLocal() as db:
            await run_morning_job(db)
        _last_morning["status"] = "success"
    except Exception as e:
        _last_morning["status"] = f"error: {e}"

async def _evening_wrapper():
    from datetime import datetime
    _last_evening["ran_at"] = datetime.now().isoformat()
    try:
        async with AsyncSessionLocal() as db:
            await run_evening_job(db)
        _last_evening["status"] = "success"
    except Exception as e:
        _last_evening["status"] = f"error: {e}"

def start_scheduler():
    scheduler.add_job(_morning_wrapper, CronTrigger(hour=6, minute=0))
    scheduler.add_job(_evening_wrapper, CronTrigger(hour=19, minute=0))
    scheduler.start()

def get_scheduler_status() -> dict:
    jobs = scheduler.get_jobs()
    next_runs = {job.id: job.next_run_time.isoformat() if job.next_run_time else None
                 for job in jobs}
    return {
        "morning": {"last": _last_morning, "next_run": next_runs.get(jobs[0].id) if jobs else None},
        "evening": {"last": _last_evening, "next_run": next_runs.get(jobs[1].id) if len(jobs) > 1 else None},
    }
```

- [ ] **Step 2: Wire scheduler into main.py lifespan**

```python
# backend/app/main.py — update lifespan:
from .scheduler import start_scheduler

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    start_scheduler()
    yield
```

- [ ] **Step 3: Commit**

```bash
git add backend/
git commit -m "feat: add APScheduler with 6am/7pm ET daily jobs"
```

---

## Phase 4: API Routes

### Task 10: Recommendations router

**Files:**
- Create: `backend/app/routers/recommendations.py`
- Create: `backend/tests/test_router_recommendations.py`

- [ ] **Step 1: Write failing tests**

```python
# backend/tests/test_router_recommendations.py
import pytest
from datetime import date
from app.models.recommendation import Recommendation, RiskLevel

@pytest.mark.asyncio
async def test_get_today_empty(client):
    resp = await client.get("/api/recommendations/today")
    assert resp.status_code == 200
    assert resp.json() == []

@pytest.mark.asyncio
async def test_get_today_returns_picks(client, db_session):
    rec = Recommendation(
        date=date.today(), ticker="NVDA", risk_level=RiskLevel.LOW,
        reasoning="test", gain_range_min=8.0, gain_range_max=15.0,
        confidence=8, data_sources={}
    )
    db_session.add(rec)
    await db_session.commit()

    resp = await client.get("/api/recommendations/today")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["ticker"] == "NVDA"

@pytest.mark.asyncio
async def test_get_by_ticker(client, db_session):
    rec = Recommendation(
        date=date.today(), ticker="AAPL", risk_level=RiskLevel.MEDIUM,
        reasoning="test", gain_range_min=5.0, gain_range_max=10.0,
        confidence=7, data_sources={}
    )
    db_session.add(rec)
    await db_session.commit()

    resp = await client.get("/api/recommendations/ticker/AAPL")
    assert resp.status_code == 200
    assert len(resp.json()) == 1
```

- [ ] **Step 2: Implement router**

```python
# backend/app/routers/recommendations.py
from datetime import date
from fastapi import APIRouter, Depends, Query, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models.recommendation import Recommendation
from app.scheduler import _morning_wrapper, _evening_wrapper

router = APIRouter(prefix="/recommendations", tags=["recommendations"])

@router.get("/today")
async def get_today(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Recommendation).where(Recommendation.date == date.today())
        .order_by(Recommendation.confidence.desc()))
    return [_to_dict(r) for r in result.scalars().all()]

@router.get("/ticker/{ticker}")
async def get_by_ticker(ticker: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Recommendation).where(Recommendation.ticker == ticker.upper())
        .order_by(Recommendation.date.desc()))
    return [_to_dict(r) for r in result.scalars().all()]

@router.get("")
async def get_by_date(date_str: str = Query(alias="date"), db: AsyncSession = Depends(get_db)):
    d = date.fromisoformat(date_str)
    result = await db.execute(
        select(Recommendation).where(Recommendation.date == d)
        .order_by(Recommendation.confidence.desc()))
    return [_to_dict(r) for r in result.scalars().all()]

@router.post("/run")
async def trigger_run(type: str = Query(default="morning"), background_tasks: BackgroundTasks = None):
    if type == "morning":
        background_tasks.add_task(_morning_wrapper)
    else:
        background_tasks.add_task(_evening_wrapper)
    return {"status": "triggered", "type": type}

def _to_dict(r: Recommendation) -> dict:
    return {
        "id": r.id, "date": r.date.isoformat(), "ticker": r.ticker,
        "risk_level": r.risk_level.value, "reasoning": r.reasoning,
        "gain_range_min": r.gain_range_min, "gain_range_max": r.gain_range_max,
        "confidence": r.confidence, "data_sources": r.data_sources,
        "created_at": r.created_at.isoformat(),
    }
```

- [ ] **Step 3: Register router in main.py**

```python
# backend/app/main.py — add:
from .routers import recommendations
app.include_router(recommendations.router, prefix="/api")
```

- [ ] **Step 4: Run tests**

```bash
cd backend && pytest tests/test_router_recommendations.py -v
```

Expected: 3 passed

- [ ] **Step 5: Commit**

```bash
git add backend/
git commit -m "feat: add recommendations API router"
```

---

### Task 11: Portfolio, Signals, Charts, Scheduler routers

**Files:**
- Create: `backend/app/routers/portfolio.py`
- Create: `backend/app/routers/signals.py`
- Create: `backend/app/routers/charts.py`
- Create: `backend/app/routers/scheduler.py`
- Create: `backend/tests/test_router_portfolio.py`

- [ ] **Step 1: Write portfolio router tests**

```python
# backend/tests/test_router_portfolio.py
import pytest

@pytest.mark.asyncio
async def test_get_paper_portfolio_empty(client):
    resp = await client.get("/api/portfolio/paper")
    assert resp.status_code == 200
    assert resp.json() == []

@pytest.mark.asyncio
async def test_add_and_get_real_holding(client):
    payload = {"ticker": "AAPL", "amount_invested": 5000.0,
               "entry_price": 175.0, "shares": 28.57, "entry_date": "2024-01-15"}
    resp = await client.post("/api/portfolio/real", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["ticker"] == "AAPL"

    resp2 = await client.get("/api/portfolio/real")
    assert len(resp2.json()) == 1

@pytest.mark.asyncio
async def test_delete_real_holding(client):
    payload = {"ticker": "TSLA", "amount_invested": 2000.0,
               "entry_price": 200.0, "shares": 10.0, "entry_date": "2024-01-15"}
    add_resp = await client.post("/api/portfolio/real", json=payload)
    holding_id = add_resp.json()["id"]

    del_resp = await client.delete(f"/api/portfolio/real/{holding_id}")
    assert del_resp.status_code == 200

    resp = await client.get("/api/portfolio/real")
    assert resp.json() == []
```

- [ ] **Step 2: Implement portfolio.py router**

```python
# backend/app/routers/portfolio.py
from datetime import date as date_type
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models.portfolio import PaperPosition, RealPosition, PositionStatus
from app.services.stock_data import get_current_price

router = APIRouter(prefix="/portfolio", tags=["portfolio"])

class RealHoldingIn(BaseModel):
    ticker: str
    amount_invested: float
    entry_price: float
    shares: float
    entry_date: str
    notes: str = ""

@router.get("/paper")
async def get_paper_portfolio(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(PaperPosition).where(PaperPosition.status == PositionStatus.OPEN))
    positions = result.scalars().all()
    out = []
    for p in positions:
        try:
            current = get_current_price(p.ticker)
        except Exception:
            current = p.entry_price
        gain_dollars = (current - p.entry_price) * p.shares
        gain_pct = ((current - p.entry_price) / p.entry_price) * 100
        out.append({
            "id": p.id, "ticker": p.ticker, "entry_date": p.entry_date.isoformat(),
            "entry_price": p.entry_price, "shares": p.shares,
            "current_price": round(current, 2),
            "gain_loss_dollars": round(gain_dollars, 2),
            "gain_loss_pct": round(gain_pct, 2),
            "recommendation_id": p.recommendation_id,
        })
    return out

@router.get("/real")
async def get_real_portfolio(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(RealPosition))
    positions = result.scalars().all()
    out = []
    for p in positions:
        try:
            current = get_current_price(p.ticker)
        except Exception:
            current = p.entry_price
        gain_dollars = (current - p.entry_price) * p.shares
        gain_pct = ((current - p.entry_price) / p.entry_price) * 100
        out.append({
            "id": p.id, "ticker": p.ticker, "entry_date": p.entry_date.isoformat(),
            "amount_invested": p.amount_invested, "entry_price": p.entry_price,
            "shares": p.shares, "notes": p.notes,
            "current_price": round(current, 2),
            "gain_loss_dollars": round(gain_dollars, 2),
            "gain_loss_pct": round(gain_pct, 2),
        })
    return out

@router.post("/real")
async def add_real_holding(body: RealHoldingIn, db: AsyncSession = Depends(get_db)):
    position = RealPosition(
        ticker=body.ticker.upper(), amount_invested=body.amount_invested,
        entry_price=body.entry_price, shares=body.shares,
        entry_date=date_type.fromisoformat(body.entry_date), notes=body.notes,
    )
    db.add(position)
    await db.commit()
    await db.refresh(position)
    return {"id": position.id, "ticker": position.ticker}

@router.delete("/real/{position_id}")
async def delete_real_holding(position_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(RealPosition).where(RealPosition.id == position_id))
    pos = result.scalar_one_or_none()
    if not pos:
        raise HTTPException(status_code=404, detail="Position not found")
    await db.delete(pos)
    await db.commit()
    return {"deleted": position_id}

@router.post("/paper/invest/{recommendation_id}")
async def manual_invest(recommendation_id: str, db: AsyncSession = Depends(get_db)):
    from app.models.recommendation import Recommendation
    from app.models.settings import AppSetting
    import json

    rec_result = await db.execute(
        select(Recommendation).where(Recommendation.id == recommendation_id))
    rec = rec_result.scalar_one_or_none()
    if not rec:
        raise HTTPException(status_code=404, detail="Recommendation not found")

    amount_result = await db.execute(
        select(AppSetting).where(AppSetting.key == "paper_investment_amount"))
    amount_setting = amount_result.scalar_one_or_none()
    amount = float(amount_setting.value) if amount_setting else 1000.0

    price = get_current_price(rec.ticker)
    position = PaperPosition(
        ticker=rec.ticker, entry_date=date_type.today(),
        entry_price=price, shares=round(amount / price, 6),
        recommendation_id=recommendation_id,
    )
    db.add(position)
    await db.commit()
    return {"id": position.id, "ticker": position.ticker, "shares": position.shares}
```

- [ ] **Step 3: Implement signals.py, charts.py, scheduler.py routers**

```python
# backend/app/routers/signals.py
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models.signal import SellSignal
from datetime import date

router = APIRouter(prefix="/signals", tags=["signals"])

@router.get("/latest")
async def get_latest_signals(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(SellSignal).order_by(SellSignal.date.desc()).limit(100))
    signals = result.scalars().all()
    return [{
        "id": s.id, "date": s.date.isoformat(), "ticker": s.ticker,
        "portfolio_type": s.portfolio_type.value, "position_id": s.position_id,
        "signal": s.signal.value, "reasoning": s.reasoning,
    } for s in signals]
```

```python
# backend/app/routers/charts.py
from fastapi import APIRouter, Query
from app.services.stock_data import get_ohlcv, get_historical_return

router = APIRouter(prefix="", tags=["charts"])

@router.get("/chart/{ticker}")
async def get_chart(ticker: str, period: str = Query(default="3mo")):
    return get_ohlcv(ticker.upper(), period=period)

@router.get("/simulate/{ticker}")
async def simulate(ticker: str, months: int = Query(default=6), amount: float = Query(default=1000)):
    return get_historical_return(ticker.upper(), months=months, amount=amount)
```

```python
# backend/app/routers/scheduler.py
from fastapi import APIRouter
from app.scheduler import get_scheduler_status

router = APIRouter(prefix="/scheduler", tags=["scheduler"])

@router.get("/status")
async def status():
    return get_scheduler_status()
```

- [ ] **Step 4: Register all routers in main.py**

```python
# backend/app/main.py — add routers:
from .routers import recommendations, portfolio, signals, charts, scheduler as scheduler_router

app.include_router(recommendations.router, prefix="/api")
app.include_router(portfolio.router, prefix="/api")
app.include_router(signals.router, prefix="/api")
app.include_router(charts.router, prefix="/api")
app.include_router(scheduler_router.router, prefix="/api")
```

- [ ] **Step 5: Run all tests**

```bash
cd backend && pytest tests/ -v
```

Expected: all pass

- [ ] **Step 6: Commit**

```bash
git add backend/
git commit -m "feat: add all API routers (portfolio, signals, charts, scheduler)"
```

---

## Phase 5: Frontend Setup

### Task 12: Initialize React frontend

**Files:**
- Create: `frontend/` (via Vite scaffold)

- [ ] **Step 1: Scaffold frontend**

```bash
cd /path/to/ai-stock-app
npm create vite@latest frontend -- --template react-ts
cd frontend && npm install
npm install -D tailwindcss postcss autoprefixer
npx tailwindcss init -p
npm install axios @tanstack/react-query recharts date-fns
npm install -D vitest @testing-library/react @testing-library/jest-dom jsdom
```

- [ ] **Step 2: Configure Tailwind**

```js
// frontend/tailwind.config.ts
import type { Config } from 'tailwindcss'
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: "#13111c",
        "bg-card": "#1a1728",
        "bg-border": "#2d2640",
        accent: "#7c3aed",
        "accent-light": "#a78bfa",
        gain: "#4ade80",
        loss: "#f87171",
        muted: "#94a3b8",
      },
    },
  },
  plugins: [],
} satisfies Config
```

- [ ] **Step 3: Configure Vite proxy (dev)**

```ts
// frontend/vite.config.ts
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: { '/api': 'http://localhost:8000' }
  },
  test: {
    environment: 'jsdom',
    setupFiles: ['./src/test-setup.ts'],
  }
})
```

```ts
// frontend/src/test-setup.ts
import '@testing-library/jest-dom'
```

- [ ] **Step 4: Create theme.ts**

```ts
// frontend/src/theme.ts
export const theme = {
  bg: "#13111c",
  bgCard: "#1a1728",
  bgBorder: "#2d2640",
  accent: "#7c3aed",
  accentLight: "#a78bfa",
  gain: "#4ade80",
  loss: "#f87171",
  muted: "#94a3b8",
  text: "#e2e8f0",
}
```

- [ ] **Step 5: Commit**

```bash
git add frontend/
git commit -m "feat: initialize React frontend with Vite, Tailwind, and dark purple theme"
```

---

### Task 13: API client layer

**Files:**
- Create: `frontend/src/api/client.ts`
- Create: `frontend/src/api/recommendations.ts`
- Create: `frontend/src/api/portfolio.ts`
- Create: `frontend/src/api/signals.ts`
- Create: `frontend/src/api/charts.ts`
- Create: `frontend/src/api/settings.ts`

- [ ] **Step 1: Create base client**

```ts
// frontend/src/api/client.ts
import axios from 'axios'
export const api = axios.create({ baseURL: '/api' })
```

- [ ] **Step 2: Create API modules**

```ts
// frontend/src/api/recommendations.ts
import { api } from './client'
export const getToday = () => api.get('/recommendations/today').then(r => r.data)
export const getByDate = (date: string) => api.get('/recommendations', { params: { date } }).then(r => r.data)
export const getByTicker = (ticker: string) => api.get(`/recommendations/ticker/${ticker}`).then(r => r.data)
export const triggerRun = (type: 'morning' | 'evening') => api.post('/recommendations/run', null, { params: { type } })
```

```ts
// frontend/src/api/portfolio.ts
import { api } from './client'
export const getPaper = () => api.get('/portfolio/paper').then(r => r.data)
export const getReal = () => api.get('/portfolio/real').then(r => r.data)
export const addReal = (data: object) => api.post('/portfolio/real', data).then(r => r.data)
export const deleteReal = (id: string) => api.delete(`/portfolio/real/${id}`)
export const investInPick = (recommendationId: string) =>
  api.post(`/portfolio/paper/invest/${recommendationId}`).then(r => r.data)
```

```ts
// frontend/src/api/signals.ts
import { api } from './client'
export const getLatest = () => api.get('/signals/latest').then(r => r.data)
```

```ts
// frontend/src/api/charts.ts
import { api } from './client'
export const getChart = (ticker: string, period = '3mo') =>
  api.get(`/chart/${ticker}`, { params: { period } }).then(r => r.data)
export const simulate = (ticker: string, months: number, amount: number) =>
  api.get(`/simulate/${ticker}`, { params: { months, amount } }).then(r => r.data)
```

```ts
// frontend/src/api/settings.ts
import { api } from './client'
export const getSettings = () => api.get('/settings').then(r => r.data)
export const updateSetting = (key: string, value: string) =>
  api.patch('/settings', { key, value }).then(r => r.data)
```

Note: Add a settings router to the backend to serve `GET /api/settings` and `PATCH /api/settings`:

```python
# backend/app/routers/settings.py
import json
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models.settings import AppSetting

router = APIRouter(prefix="/settings", tags=["settings"])

_DEFAULTS = {"auto_invest": "true", "paper_investment_amount": "1000"}

@router.get("")
async def get_settings(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(AppSetting))
    rows = {r.key: r.value for r in result.scalars().all()}
    return {**_DEFAULTS, **rows}

class SettingIn(BaseModel):
    key: str
    value: str

@router.patch("")
async def update_setting(body: SettingIn, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(AppSetting).where(AppSetting.key == body.key))
    setting = result.scalar_one_or_none()
    if setting:
        setting.value = body.value
    else:
        db.add(AppSetting(key=body.key, value=body.value))
    await db.commit()
    return {"key": body.key, "value": body.value}
```

- [ ] **Step 3: Register settings router in main.py**

Add to `backend/app/main.py`:
```python
from .routers import settings as settings_router
app.include_router(settings_router.router, prefix="/api")
```

- [ ] **Step 4: Write settings router test**

```python
# backend/tests/test_router_settings.py
import pytest

@pytest.mark.asyncio
async def test_get_settings_returns_defaults(client):
    resp = await client.get("/api/settings")
    assert resp.status_code == 200
    data = resp.json()
    assert data["auto_invest"] == "true"
    assert data["paper_investment_amount"] == "1000"

@pytest.mark.asyncio
async def test_update_setting(client):
    resp = await client.patch("/api/settings", json={"key": "auto_invest", "value": "false"})
    assert resp.status_code == 200
    resp2 = await client.get("/api/settings")
    assert resp2.json()["auto_invest"] == "false"
```

- [ ] **Step 5: Run settings tests**

```bash
cd backend && pytest tests/test_router_settings.py -v
```

Expected: 2 passed

- [ ] **Step 6: Commit**

```bash
git add frontend/ backend/
git commit -m "feat: add frontend API client layer, settings router, and settings tests"
```

---

## Phase 6: Frontend Components

### Task 14: Shared components + Layout

**Files:**
- Create: `frontend/src/components/shared/RiskBadge.tsx`
- Create: `frontend/src/components/shared/SignalBadge.tsx`
- Create: `frontend/src/components/shared/StockChart.tsx`
- Create: `frontend/src/components/Layout.tsx`
- Create: `frontend/src/App.tsx`

- [ ] **Step 1: Write test for RiskBadge**

```tsx
// frontend/src/components/shared/RiskBadge.test.tsx
import { render, screen } from '@testing-library/react'
import { RiskBadge } from './RiskBadge'

test('renders LOW badge with green color', () => {
  render(<RiskBadge level="LOW" />)
  expect(screen.getByText('LOW')).toBeInTheDocument()
})

test('renders MEME badge', () => {
  render(<RiskBadge level="MEME" />)
  expect(screen.getByText('MEME')).toBeInTheDocument()
})
```

- [ ] **Step 2: Run test — expect failure**

```bash
cd frontend && npx vitest run src/components/shared/RiskBadge.test.tsx
```

- [ ] **Step 3: Implement shared components**

```tsx
// frontend/src/components/shared/RiskBadge.tsx
const COLORS: Record<string, string> = {
  LOW: "bg-green-900/40 text-green-400 border-green-600",
  MEDIUM: "bg-yellow-900/40 text-yellow-400 border-yellow-600",
  HIGH: "bg-orange-900/40 text-orange-400 border-orange-600",
  MEME: "bg-purple-900/40 text-purple-400 border-purple-600",
}
export function RiskBadge({ level }: { level: string }) {
  return (
    <span className={`text-xs font-bold px-2 py-0.5 rounded border ${COLORS[level] ?? COLORS.MEDIUM}`}>
      {level}
    </span>
  )
}
```

```tsx
// frontend/src/components/shared/SignalBadge.tsx
const COLORS: Record<string, string> = {
  HOLD: "bg-blue-900/40 text-blue-400 border-blue-600",
  SELL: "bg-red-900/40 text-red-400 border-red-600",
  BUY_MORE: "bg-green-900/40 text-green-400 border-green-600",
}
export function SignalBadge({ signal }: { signal: string }) {
  return (
    <span className={`text-xs font-bold px-2 py-0.5 rounded border ${COLORS[signal] ?? COLORS.HOLD}`}>
      {signal}
    </span>
  )
}
```

```tsx
// frontend/src/components/shared/StockChart.tsx
import { ResponsiveContainer, ComposedChart, Line, XAxis, YAxis, Tooltip, CartesianGrid } from 'recharts'

interface OHLCVPoint { date: string; close: number }

export function StockChart({ data, ticker }: { data: OHLCVPoint[]; ticker: string }) {
  if (!data.length) return <div className="text-muted text-sm">No chart data</div>
  return (
    <ResponsiveContainer width="100%" height={200}>
      <ComposedChart data={data}>
        <CartesianGrid strokeDasharray="3 3" stroke="#2d2640" />
        <XAxis dataKey="date" tick={{ fill: '#94a3b8', fontSize: 11 }}
          tickFormatter={d => d.slice(5)} />
        <YAxis tick={{ fill: '#94a3b8', fontSize: 11 }} domain={['auto', 'auto']} />
        <Tooltip contentStyle={{ background: '#1a1728', border: '1px solid #2d2640', color: '#e2e8f0' }} />
        <Line type="monotone" dataKey="close" stroke="#a78bfa" dot={false} strokeWidth={2} />
      </ComposedChart>
    </ResponsiveContainer>
  )
}
```

- [ ] **Step 4: Implement Layout.tsx**

```tsx
// frontend/src/components/Layout.tsx
import { useState } from 'react'
import { TodaysPicks } from './tabs/TodaysPicks'
import { Portfolio } from './tabs/Portfolio'
import { History } from './tabs/History'
import { Settings } from './tabs/Settings'

const TABS = [
  { id: 'picks', label: "Today's Picks", icon: "🤖" },
  { id: 'portfolio', label: 'Portfolio', icon: "📊" },
  { id: 'history', label: 'History', icon: "📅" },
  { id: 'settings', label: 'Settings', icon: "⚙️" },
]

export function Layout() {
  const [active, setActive] = useState('picks')

  return (
    <div className="min-h-screen bg-bg text-slate-200 flex flex-col">
      {/* Desktop top nav */}
      <nav className="hidden md:flex items-center gap-1 px-6 py-3 border-b border-bg-border bg-bg-card">
        <span className="font-bold text-accent-light mr-6">AI Stock</span>
        {TABS.map(t => (
          <button key={t.id} onClick={() => setActive(t.id)}
            className={`px-4 py-2 rounded text-sm font-medium transition-colors ${
              active === t.id
                ? 'bg-accent text-white'
                : 'text-muted hover:text-slate-200 hover:bg-bg-border'
            }`}>
            {t.label}
          </button>
        ))}
      </nav>

      {/* Mobile header */}
      <div className="md:hidden px-4 py-3 border-b border-bg-border bg-bg-card">
        <span className="font-bold text-accent-light">AI Stock</span>
      </div>

      {/* Content */}
      <main className="flex-1 overflow-auto px-4 md:px-6 py-4 pb-20 md:pb-4">
        {active === 'picks' && <TodaysPicks />}
        {active === 'portfolio' && <Portfolio />}
        {active === 'history' && <History />}
        {active === 'settings' && <Settings />}
      </main>

      {/* Mobile bottom nav */}
      <nav className="md:hidden fixed bottom-0 left-0 right-0 bg-bg-card border-t border-bg-border
        flex justify-around py-2 z-10">
        {TABS.map(t => (
          <button key={t.id} onClick={() => setActive(t.id)}
            className={`flex flex-col items-center gap-0.5 px-3 py-1 rounded text-xs ${
              active === t.id ? 'text-accent-light' : 'text-muted'
            }`}>
            <span className="text-lg">{t.icon}</span>
            <span>{t.label}</span>
          </button>
        ))}
      </nav>
    </div>
  )
}
```

- [ ] **Step 5: Wire up App.tsx**

```tsx
// frontend/src/App.tsx
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { Layout } from './components/Layout'
const queryClient = new QueryClient()
export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <Layout />
    </QueryClientProvider>
  )
}
```

```tsx
// frontend/src/main.tsx
import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App'
import './index.css'
ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode><App /></React.StrictMode>
)
```

```css
/* frontend/src/index.css */
@tailwind base;
@tailwind components;
@tailwind utilities;
body { background-color: #13111c; }
```

- [ ] **Step 6: Run test**

```bash
cd frontend && npx vitest run src/components/shared/RiskBadge.test.tsx
```

Expected: 2 passed

- [ ] **Step 7: Commit**

```bash
git add frontend/
git commit -m "feat: add Layout, shared badges, StockChart component, and App wiring"
```

---

### Task 15: Today's Picks tab

**Files:**
- Create: `frontend/src/components/picks/PickCard.tsx`
- Create: `frontend/src/components/picks/SimulatorWidget.tsx`
- Create: `frontend/src/components/tabs/TodaysPicks.tsx`
- Create: `frontend/src/hooks/useRecommendations.ts`

- [ ] **Step 1: Implement hooks**

```ts
// frontend/src/hooks/useRecommendations.ts
import { useQuery } from '@tanstack/react-query'
import { getToday, getByDate, getByTicker } from '../api/recommendations'

export const useToday = () => useQuery({ queryKey: ['recommendations', 'today'], queryFn: getToday })
export const useByDate = (date: string) =>
  useQuery({ queryKey: ['recommendations', date], queryFn: () => getByDate(date), enabled: !!date })
export const useByTicker = (ticker: string) =>
  useQuery({ queryKey: ['recommendations', 'ticker', ticker], queryFn: () => getByTicker(ticker), enabled: !!ticker })
```

- [ ] **Step 2: Implement SimulatorWidget**

```tsx
// frontend/src/components/picks/SimulatorWidget.tsx
import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { simulate } from '../../api/charts'

export function SimulatorWidget({ ticker }: { ticker: string }) {
  const [months, setMonths] = useState(6)
  const [amount, setAmount] = useState(1000)
  const { data, refetch, isFetching } = useQuery({
    queryKey: ['simulate', ticker, months, amount],
    queryFn: () => simulate(ticker, months, amount),
    enabled: false,
  })

  return (
    <div className="mt-3 p-3 bg-bg rounded border border-bg-border">
      <p className="text-xs text-muted mb-2 font-medium">What if you had invested...</p>
      <div className="flex gap-2 items-center flex-wrap">
        <input type="number" value={amount} onChange={e => setAmount(+e.target.value)}
          className="w-24 bg-bg-card border border-bg-border rounded px-2 py-1 text-sm text-slate-200" />
        <span className="text-muted text-xs">dollars</span>
        <select value={months} onChange={e => setMonths(+e.target.value)}
          className="bg-bg-card border border-bg-border rounded px-2 py-1 text-sm text-slate-200">
          {[1,3,6,12].map(m => <option key={m} value={m}>{m} months ago</option>)}
        </select>
        <button onClick={() => refetch()}
          className="bg-accent text-white px-3 py-1 rounded text-sm hover:bg-accent/80">
          Calculate
        </button>
      </div>
      {data && (
        <div className="mt-2 text-sm">
          <span className="text-muted">Entry: </span><span>${data.entry_price}</span>
          <span className="text-muted ml-3">Now: </span><span>${data.current_price}</span>
          <span className="text-muted ml-3">Value: </span>
          <span className={data.gain_dollars >= 0 ? 'text-gain' : 'text-loss'}>
            ${data.current_value.toLocaleString()} ({data.gain_pct > 0 ? '+' : ''}{data.gain_pct.toFixed(1)}%)
          </span>
        </div>
      )}
    </div>
  )
}
```

- [ ] **Step 3: Implement PickCard**

```tsx
// frontend/src/components/picks/PickCard.tsx
import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { RiskBadge } from '../shared/RiskBadge'
import { StockChart } from '../shared/StockChart'
import { SimulatorWidget } from './SimulatorWidget'
import { getChart } from '../../api/charts'
import { investInPick } from '../../api/portfolio'

interface Pick {
  id: string; ticker: string; risk_level: string; reasoning: string;
  gain_range_min: number; gain_range_max: number; confidence: number;
  data_sources: Record<string, number>;
}

export function PickCard({ pick }: { pick: Pick }) {
  const [expanded, setExpanded] = useState(false)
  const qc = useQueryClient()
  const { data: chartData } = useQuery({
    queryKey: ['chart', pick.ticker],
    queryFn: () => getChart(pick.ticker),
    enabled: expanded,
  })
  const investMutation = useMutation({
    mutationFn: () => investInPick(pick.id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['portfolio'] }),
  })

  return (
    <div className="bg-bg-card border border-bg-border rounded-lg p-4 mb-3">
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-2 flex-wrap">
          <span className="text-xl font-bold text-accent-light">{pick.ticker}</span>
          <RiskBadge level={pick.risk_level} />
          <span className="text-gain text-sm font-medium">
            +{pick.gain_range_min}–{pick.gain_range_max}% potential
          </span>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-muted text-xs">Confidence: {pick.confidence}/10</span>
          <button onClick={() => investMutation.mutate()}
            disabled={investMutation.isPending}
            className="bg-accent text-white text-xs px-2 py-1 rounded hover:bg-accent/80 disabled:opacity-50">
            {investMutation.isPending ? '...' : 'Invest $1K'}
          </button>
          <button onClick={() => setExpanded(!expanded)}
            className="text-muted hover:text-slate-200 text-xs">
            {expanded ? '▲ Less' : '▼ More'}
          </button>
        </div>
      </div>

      {/* Confidence bar */}
      <div className="mt-2 h-1.5 bg-bg-border rounded-full overflow-hidden">
        <div className="h-full bg-accent rounded-full" style={{ width: `${pick.confidence * 10}%` }} />
      </div>

      <p className="mt-2 text-sm text-slate-300 leading-relaxed">{pick.reasoning}</p>

      {expanded && (
        <div className="mt-3">
          {chartData && <StockChart data={chartData} ticker={pick.ticker} />}
          <SimulatorWidget ticker={pick.ticker} />
          <div className="mt-3 text-xs text-muted">
            <span className="font-medium">Sources: </span>
            {Object.entries(pick.data_sources).map(([src, pct]) => (
              <span key={src} className="mr-2">{src}: {Math.round((pct as number) * 100)}%</span>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
```

- [ ] **Step 4: Implement TodaysPicks tab**

```tsx
// frontend/src/components/tabs/TodaysPicks.tsx
import { useToday } from '../../hooks/useRecommendations'
import { PickCard } from '../picks/PickCard'
import { triggerRun } from '../../api/recommendations'
import { useState } from 'react'

export function TodaysPicks() {
  const { data: picks, isLoading, refetch } = useToday()
  const [triggering, setTriggering] = useState(false)

  const handleTrigger = async (type: 'morning' | 'evening') => {
    setTriggering(true)
    await triggerRun(type)
    setTimeout(() => { refetch(); setTriggering(false) }, 3000)
  }

  if (isLoading) return <div className="text-muted text-sm mt-8 text-center">Loading picks...</div>

  return (
    <div className="max-w-2xl mx-auto">
      <div className="flex items-center justify-between mb-4">
        <div>
          <h1 className="text-lg font-bold text-slate-100">Today's AI Picks</h1>
          <p className="text-muted text-xs">{new Date().toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric' })}</p>
        </div>
        <div className="flex gap-2">
          <button onClick={() => handleTrigger('morning')} disabled={triggering}
            className="text-xs bg-bg-card border border-bg-border px-2 py-1 rounded hover:border-accent text-muted hover:text-accent-light disabled:opacity-50">
            {triggering ? 'Running...' : 'Run AM'}
          </button>
          <button onClick={() => handleTrigger('evening')} disabled={triggering}
            className="text-xs bg-bg-card border border-bg-border px-2 py-1 rounded hover:border-accent text-muted hover:text-accent-light disabled:opacity-50">
            PM
          </button>
        </div>
      </div>

      {!picks?.length ? (
        <div className="text-center py-12 text-muted">
          <p className="text-lg mb-2">No picks yet for today.</p>
          <p className="text-sm">Picks are generated at 6am ET. Click "Run AM" to trigger manually.</p>
        </div>
      ) : (
        picks.map((pick: any) => <PickCard key={pick.id} pick={pick} />)
      )}
    </div>
  )
}
```

- [ ] **Step 5: Commit**

```bash
git add frontend/
git commit -m "feat: add Today's Picks tab with expandable cards, charts, and simulator"
```

---

### Task 16: Portfolio tab

**Files:**
- Create: `frontend/src/components/portfolio/PositionRow.tsx`
- Create: `frontend/src/components/portfolio/AddHoldingForm.tsx`
- Create: `frontend/src/components/portfolio/PaperPortfolio.tsx`
- Create: `frontend/src/components/portfolio/RealPortfolio.tsx`
- Create: `frontend/src/components/tabs/Portfolio.tsx`
- Create: `frontend/src/hooks/usePortfolio.ts`

- [ ] **Step 1: Implement hooks and PositionRow**

```ts
// frontend/src/hooks/usePortfolio.ts
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { getPaper, getReal, addReal, deleteReal } from '../api/portfolio'
import { getLatest } from '../api/signals'

export const usePaperPortfolio = () => useQuery({ queryKey: ['portfolio', 'paper'], queryFn: getPaper })
export const useRealPortfolio = () => useQuery({ queryKey: ['portfolio', 'real'], queryFn: getReal })
export const useSignals = () => useQuery({ queryKey: ['signals'], queryFn: getLatest })

export function useAddReal() {
  const qc = useQueryClient()
  return useMutation({ mutationFn: addReal, onSuccess: () => qc.invalidateQueries({ queryKey: ['portfolio', 'real'] }) })
}
export function useDeleteReal() {
  const qc = useQueryClient()
  return useMutation({ mutationFn: deleteReal, onSuccess: () => qc.invalidateQueries({ queryKey: ['portfolio', 'real'] }) })
}
```

```tsx
// frontend/src/components/portfolio/PositionRow.tsx
import { SignalBadge } from '../shared/SignalBadge'

interface Position {
  id: string; ticker: string; entry_price: number; current_price: number;
  gain_loss_dollars: number; gain_loss_pct: number; shares: number;
}

export function PositionRow({ position, signal, onDelete }: {
  position: Position; signal?: { signal: string }; onDelete?: () => void
}) {
  const isGain = position.gain_loss_dollars >= 0
  return (
    <div className="flex items-center justify-between py-2 border-b border-bg-border last:border-0">
      <div className="flex items-center gap-2">
        <span className="font-bold text-accent-light w-16">{position.ticker}</span>
        {signal && <SignalBadge signal={signal.signal} />}
      </div>
      <div className="flex items-center gap-4 text-sm">
        <span className="text-muted">${position.entry_price.toFixed(2)}</span>
        <span className="text-slate-200">${position.current_price.toFixed(2)}</span>
        <span className={isGain ? 'text-gain' : 'text-loss'}>
          {isGain ? '+' : ''}${position.gain_loss_dollars.toFixed(2)}
          ({isGain ? '+' : ''}{position.gain_loss_pct.toFixed(1)}%)
        </span>
        {onDelete && (
          <button onClick={onDelete} className="text-muted hover:text-loss text-xs">✕</button>
        )}
      </div>
    </div>
  )
}
```

- [ ] **Step 2: Implement AddHoldingForm**

```tsx
// frontend/src/components/portfolio/AddHoldingForm.tsx
import { useState } from 'react'
import { useAddReal } from '../../hooks/usePortfolio'

export function AddHoldingForm() {
  const [form, setForm] = useState({ ticker: '', amount_invested: '', entry_price: '', shares: '', entry_date: '' })
  const mutation = useAddReal()

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    mutation.mutate({
      ...form,
      amount_invested: parseFloat(form.amount_invested),
      entry_price: parseFloat(form.entry_price),
      shares: parseFloat(form.shares),
    })
    setForm({ ticker: '', amount_invested: '', entry_price: '', shares: '', entry_date: '' })
  }

  const inputClass = "bg-bg border border-bg-border rounded px-2 py-1 text-sm text-slate-200 w-full"

  return (
    <form onSubmit={handleSubmit} className="mt-4 p-3 bg-bg rounded border border-bg-border">
      <p className="text-xs text-muted font-medium mb-2">Add Real Holding</p>
      <div className="grid grid-cols-2 gap-2">
        <input placeholder="TICKER" value={form.ticker} onChange={e => setForm(f => ({...f, ticker: e.target.value.toUpperCase()}))} className={inputClass} required />
        <input type="number" placeholder="Amount ($)" value={form.amount_invested} onChange={e => setForm(f => ({...f, amount_invested: e.target.value}))} className={inputClass} required />
        <input type="number" placeholder="Entry Price" value={form.entry_price} onChange={e => setForm(f => ({...f, entry_price: e.target.value}))} className={inputClass} required />
        <input type="number" placeholder="Shares" value={form.shares} onChange={e => setForm(f => ({...f, shares: e.target.value}))} className={inputClass} required />
        <input type="date" value={form.entry_date} onChange={e => setForm(f => ({...f, entry_date: e.target.value}))} className={inputClass} required />
        <button type="submit" disabled={mutation.isPending}
          className="bg-accent text-white rounded py-1 text-sm hover:bg-accent/80 disabled:opacity-50">
          {mutation.isPending ? '...' : 'Add'}
        </button>
      </div>
    </form>
  )
}
```

- [ ] **Step 3: Implement portfolio column components and tab**

```tsx
// frontend/src/components/portfolio/PaperPortfolio.tsx
import { usePaperPortfolio, useSignals } from '../../hooks/usePortfolio'
import { PositionRow } from './PositionRow'

export function PaperPortfolio() {
  const { data: positions, isLoading } = usePaperPortfolio()
  const { data: signals } = useSignals()

  const totalGain = positions?.reduce((acc: number, p: any) => acc + p.gain_loss_dollars, 0) ?? 0

  return (
    <div className="flex-1 min-w-0">
      <div className="flex items-center justify-between mb-2">
        <h2 className="font-bold text-slate-100">Paper Portfolio</h2>
        <span className={`text-sm font-bold ${totalGain >= 0 ? 'text-gain' : 'text-loss'}`}>
          {totalGain >= 0 ? '+' : ''}${totalGain.toFixed(2)}
        </span>
      </div>
      {isLoading ? <p className="text-muted text-sm">Loading...</p> :
        !positions?.length ? <p className="text-muted text-sm">No paper positions yet.</p> :
          positions.map((p: any) => (
            <PositionRow key={p.id} position={p}
              signal={signals?.find((s: any) => s.position_id === p.id)} />
          ))
      }
    </div>
  )
}
```

```tsx
// frontend/src/components/portfolio/RealPortfolio.tsx
import { useRealPortfolio, useDeleteReal, useSignals } from '../../hooks/usePortfolio'
import { PositionRow } from './PositionRow'
import { AddHoldingForm } from './AddHoldingForm'

export function RealPortfolio() {
  const { data: positions, isLoading } = useRealPortfolio()
  const { data: signals } = useSignals()
  const deleteMutation = useDeleteReal()
  const totalGain = positions?.reduce((acc: number, p: any) => acc + p.gain_loss_dollars, 0) ?? 0

  return (
    <div className="flex-1 min-w-0">
      <div className="flex items-center justify-between mb-2">
        <h2 className="font-bold text-slate-100">Real Holdings</h2>
        <span className={`text-sm font-bold ${totalGain >= 0 ? 'text-gain' : 'text-loss'}`}>
          {totalGain >= 0 ? '+' : ''}${totalGain.toFixed(2)}
        </span>
      </div>
      {isLoading ? <p className="text-muted text-sm">Loading...</p> :
        !positions?.length ? <p className="text-muted text-sm">No real holdings added yet.</p> :
          positions.map((p: any) => (
            <PositionRow key={p.id} position={p}
              signal={signals?.find((s: any) => s.position_id === p.id)}
              onDelete={() => deleteMutation.mutate(p.id)} />
          ))
      }
      <AddHoldingForm />
    </div>
  )
}
```

```tsx
// frontend/src/components/tabs/Portfolio.tsx
import { PaperPortfolio } from '../portfolio/PaperPortfolio'
import { RealPortfolio } from '../portfolio/RealPortfolio'

export function Portfolio() {
  return (
    <div className="max-w-4xl mx-auto">
      <h1 className="text-lg font-bold text-slate-100 mb-4">Portfolio</h1>
      <div className="flex flex-col md:flex-row gap-6">
        <PaperPortfolio />
        <div className="hidden md:block w-px bg-bg-border" />
        <RealPortfolio />
      </div>
    </div>
  )
}
```

- [ ] **Step 4: Commit**

```bash
git add frontend/
git commit -m "feat: add Portfolio tab with paper and real holdings columns"
```

---

### Task 17: History and Settings tabs

**Files:**
- Create: `frontend/src/components/tabs/History.tsx`
- Create: `frontend/src/components/tabs/Settings.tsx`

- [ ] **Step 1: Implement History tab**

```tsx
// frontend/src/components/tabs/History.tsx
import { useState } from 'react'
import { useByDate, useByTicker } from '../../hooks/useRecommendations'
import { RiskBadge } from '../shared/RiskBadge'

function PickRow({ pick }: { pick: any }) {
  return (
    <div className="py-3 border-b border-bg-border last:border-0">
      <div className="flex items-center gap-2 flex-wrap">
        <span className="font-bold text-accent-light">{pick.ticker}</span>
        <RiskBadge level={pick.risk_level} />
        <span className="text-gain text-xs">+{pick.gain_range_min}–{pick.gain_range_max}%</span>
        <span className="text-muted text-xs ml-auto">{pick.date}</span>
      </div>
      <p className="text-sm text-slate-300 mt-1">{pick.reasoning}</p>
    </div>
  )
}

export function History() {
  const [mode, setMode] = useState<'date' | 'ticker'>('date')
  const [selectedDate, setSelectedDate] = useState(new Date().toISOString().split('T')[0])
  const [tickerInput, setTickerInput] = useState('')
  const [searchTicker, setSearchTicker] = useState('')

  const { data: datePicks, isLoading: dateLoading } = useByDate(mode === 'date' ? selectedDate : '')
  const { data: tickerPicks, isLoading: tickerLoading } = useByTicker(mode === 'ticker' ? searchTicker : '')

  const picks = mode === 'date' ? datePicks : tickerPicks
  const isLoading = mode === 'date' ? dateLoading : tickerLoading

  return (
    <div className="max-w-2xl mx-auto">
      <h1 className="text-lg font-bold text-slate-100 mb-4">History</h1>

      {/* Mode toggle */}
      <div className="flex gap-2 mb-4">
        <button onClick={() => setMode('date')}
          className={`px-3 py-1.5 rounded text-sm font-medium ${mode === 'date' ? 'bg-accent text-white' : 'bg-bg-card border border-bg-border text-muted'}`}>
          Browse by Date
        </button>
        <button onClick={() => setMode('ticker')}
          className={`px-3 py-1.5 rounded text-sm font-medium ${mode === 'ticker' ? 'bg-accent text-white' : 'bg-bg-card border border-bg-border text-muted'}`}>
          Search by Ticker
        </button>
      </div>

      {mode === 'date' ? (
        <input type="date" value={selectedDate} onChange={e => setSelectedDate(e.target.value)}
          className="bg-bg-card border border-bg-border rounded px-3 py-2 text-slate-200 mb-4 w-full" />
      ) : (
        <div className="flex gap-2 mb-4">
          <input placeholder="Enter ticker (e.g. NVDA)" value={tickerInput}
            onChange={e => setTickerInput(e.target.value.toUpperCase())}
            className="flex-1 bg-bg-card border border-bg-border rounded px-3 py-2 text-slate-200" />
          <button onClick={() => setSearchTicker(tickerInput)}
            className="bg-accent text-white px-4 py-2 rounded text-sm">Search</button>
        </div>
      )}

      <div className="bg-bg-card border border-bg-border rounded-lg p-4">
        {isLoading ? <p className="text-muted text-sm">Loading...</p> :
          !picks?.length ? <p className="text-muted text-sm">No recommendations found.</p> :
            picks.map((p: any) => <PickRow key={p.id} pick={p} />)
        }
      </div>
    </div>
  )
}
```

- [ ] **Step 2: Implement Settings tab**

```tsx
// frontend/src/components/tabs/Settings.tsx
import { useState, useEffect } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { getSettings, updateSetting } from '../../api/settings'

export function Settings() {
  const qc = useQueryClient()
  const { data: settings } = useQuery({ queryKey: ['settings'], queryFn: getSettings })
  const mutation = useMutation({
    mutationFn: ({ key, value }: { key: string; value: string }) => updateSetting(key, value),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['settings'] }),
  })

  const [amount, setAmount] = useState('1000')
  useEffect(() => {
    if (settings?.paper_investment_amount) setAmount(settings.paper_investment_amount)
  }, [settings])

  const autoInvest = settings?.auto_invest === 'true'

  return (
    <div className="max-w-lg mx-auto">
      <h1 className="text-lg font-bold text-slate-100 mb-4">Settings</h1>
      <div className="bg-bg-card border border-bg-border rounded-lg divide-y divide-bg-border">
        <div className="flex items-center justify-between p-4">
          <div>
            <p className="text-slate-200 text-sm font-medium">Auto-invest in morning picks</p>
            <p className="text-muted text-xs mt-0.5">Automatically paper-invest when morning picks are generated</p>
          </div>
          <button onClick={() => mutation.mutate({ key: 'auto_invest', value: autoInvest ? 'false' : 'true' })}
            className={`relative w-10 h-6 rounded-full transition-colors ${autoInvest ? 'bg-accent' : 'bg-bg-border'}`}>
            <span className={`absolute top-0.5 w-5 h-5 rounded-full bg-white transition-transform ${autoInvest ? 'translate-x-4' : 'translate-x-0.5'}`} />
          </button>
        </div>
        <div className="flex items-center justify-between p-4">
          <div>
            <p className="text-slate-200 text-sm font-medium">Paper investment amount</p>
            <p className="text-muted text-xs mt-0.5">Amount invested per pick in the paper portfolio</p>
          </div>
          <div className="flex items-center gap-2">
            <span className="text-muted text-sm">$</span>
            <input type="number" value={amount} onChange={e => setAmount(e.target.value)}
              className="w-20 bg-bg border border-bg-border rounded px-2 py-1 text-sm text-slate-200" />
            <button onClick={() => mutation.mutate({ key: 'paper_investment_amount', value: amount })}
              className="bg-accent text-white text-xs px-2 py-1 rounded">Save</button>
          </div>
        </div>
      </div>
    </div>
  )
}
```

- [ ] **Step 3: Commit**

```bash
git add frontend/
git commit -m "feat: add History and Settings tabs"
```

---

## Phase 7: Deployment

### Task 18: Dockerfiles and Railway config

**Files:**
- Create: `backend/Dockerfile`
- Create: `frontend/Dockerfile`
- Create: `railway.toml`
- Create: `.env.example`

- [ ] **Step 1: Backend Dockerfile**

```dockerfile
# backend/Dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

- [ ] **Step 2: Frontend Dockerfile**

```dockerfile
# frontend/Dockerfile
FROM node:20-slim AS build
WORKDIR /app
COPY package*.json .
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
```

```nginx
# frontend/nginx.conf
server {
    listen 80;
    root /usr/share/nginx/html;
    index index.html;
    location / {
        try_files $uri $uri/ /index.html;
    }
}
```

- [ ] **Step 3: Use build-time API URL (Railway approach)**

The frontend calls the backend via a `VITE_API_URL` environment variable set at build time in Railway — no nginx proxy needed.

```ts
// frontend/src/api/client.ts — update to:
import axios from 'axios'
export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL ?? 'http://localhost:8000/api'
})
```

Set `VITE_API_URL=https://your-backend.up.railway.app/api` in the Railway frontend service's environment variables before deploying.

- [ ] **Step 4: railway.toml**

```toml
# railway.toml
[build]
builder = "DOCKERFILE"

[[services]]
name = "backend"
source = "backend"

[services.build]
dockerfilePath = "Dockerfile"

[services.deploy]
startCommand = "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT"
healthcheckPath = "/health"

[[services]]
name = "frontend"
source = "frontend"

[services.build]
dockerfilePath = "Dockerfile"
```

- [ ] **Step 5: Create .env.example**

```bash
# .env.example
DATABASE_URL=postgresql://user:pass@host:5432/dbname
ANTHROPIC_API_KEY=sk-ant-...
REDDIT_CLIENT_ID=your_reddit_client_id
REDDIT_CLIENT_SECRET=your_reddit_client_secret
REDDIT_USER_AGENT=ai-stock-app/1.0 by u/yourusername
FRONTEND_URL=https://your-frontend.up.railway.app
VITE_API_URL=https://your-backend.up.railway.app/api
```

- [ ] **Step 6: Run full backend test suite**

```bash
cd backend && pytest tests/ -v --tb=short
```

Expected: all tests pass

- [ ] **Step 7: Run frontend dev build to check for type errors**

```bash
cd frontend && npm run build
```

Expected: successful build with no TypeScript errors

- [ ] **Step 8: Final commit**

```bash
git add .
git commit -m "feat: add Dockerfiles, Railway config, and deployment setup"
```

---

## Setup Checklist (before first deploy)

1. Create a Reddit app at https://www.reddit.com/prefs/apps (choose "script" type) — get client ID and secret
2. Get Anthropic API key from https://console.anthropic.com
3. Create Railway project, add PostgreSQL plugin
4. Set all environment variables in Railway dashboard for both services
5. Run `alembic upgrade head` once (Railway deploy command handles this automatically)
6. Trigger first morning run manually via `POST /api/recommendations/run?type=morning`

---

## Running Locally

```bash
# Terminal 1 — backend
cd backend
cp ../.env.example .env  # fill in values
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload

# Terminal 2 — frontend
cd frontend
npm install
npm run dev
# Open http://localhost:5173
```
