# AI Stock App — System Design

**Date:** 2026-03-22
**Status:** Approved
**Scope:** Full system — all features designed in one spec, implemented in phased sub-projects

---

## Overview

A web application that uses AI to monitor financial news, Reddit/WallStreetBets, and social sentiment to generate daily stock pick recommendations. It tracks a fake paper portfolio (auto-investing $1000 per pick) alongside the user's real holdings, provides buy/sell/hold signals, and maintains a searchable historical record of all recommendations.

**Hosting:** Railway (frontend + backend + PostgreSQL)
**Future:** React Native mobile app (iOS + Android) consuming the same FastAPI backend — no backend changes needed when that phase begins

---

## Architecture

Three Railway services:

| Service | Tech | Purpose |
|---|---|---|
| Frontend | React (Vite) | Tab-based UI, dark + purple theme |
| Backend | FastAPI (Python) + APScheduler | REST API + scheduled AI jobs |
| Database | PostgreSQL (Railway managed) | All persistent data |

Single backend monolith handles both the REST API and background scheduler jobs. No separate worker service needed for MVP.

---

## Data Sources

The scraper runs twice daily and pulls from:

| Source | Library | Data Collected |
|---|---|---|
| Reddit / WallStreetBets | `praw` (Reddit API, free tier) | Hot posts, comments, ticker mentions, upvote sentiment |
| Financial news | `feedparser` + `newspaper3k` | Yahoo Finance News, MarketWatch, Reuters RSS |
| Stock prices & history | `yfinance` | OHLCV data, historical prices, chart data |
| StockTwits | REST API (no key required) | Real-time ticker sentiment + message volume |

The scraper extracts ticker mentions, scores sentiment per source, and packages a structured payload for the AI model.

---

## AI Recommendation Engine

**Model:** `claude-opus-4-6` (Anthropic Claude API)

### Morning Run — 6:00am ET

Input to Claude:
- Top ticker mentions + sentiment scores aggregated from all sources
- Recent price/volume anomalies detected via yfinance
- Current paper portfolio open positions (to avoid redundant picks)
- Current real portfolio holdings (for context)

Output (3–7 picks):
- Ticker + company name
- Risk level: `LOW` | `MEDIUM` | `HIGH` | `MEME`
- Reasoning: 2–3 sentences citing specific sources
- Potential gain range: e.g., "+8–15% over 2–4 weeks"
- Confidence score: 1–10

### Evening Run — 7:00pm ET

Input to Claude:
- All open paper and real portfolio positions
- Day's news and sentiment changes
- Current prices vs entry prices

Output (per position):
- Signal: `HOLD` | `SELL` | `BUY_MORE`
- Reasoning for any non-HOLD signal
- Updated notes on how the day's events affect each holding

---

## Database Schema

### `recommendations`
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| date | DATE | Date of the run |
| ticker | VARCHAR | e.g., "NVDA" |
| risk_level | ENUM | LOW, MEDIUM, HIGH, MEME |
| reasoning | TEXT | AI-generated explanation |
| gain_range_min | FLOAT | e.g., 8.0 (percent) |
| gain_range_max | FLOAT | e.g., 15.0 (percent) |
| confidence | INT | 1–10 |
| data_sources | JSONB | Breakdown of sources that drove the pick |
| created_at | TIMESTAMPTZ | |

Note: `recommendations` stores only morning picks. Evening run outputs go exclusively into `sell_signals`.

### `paper_portfolio`
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| ticker | VARCHAR | |
| entry_date | DATE | |
| entry_price | FLOAT | Price at time of auto-invest |
| shares | FLOAT | $1000 / entry_price |
| status | ENUM | OPEN, CLOSED |
| close_date | DATE | Nullable |
| close_price | FLOAT | Nullable |
| recommendation_id | UUID FK | Links to the pick that created it |

**Closing paper positions:** When the evening AI run emits a `SELL` signal for a paper position, the system automatically closes it using that day's closing price (fetched from yfinance at 7pm ET). The user can also manually close a position via the Portfolio tab. No partial closes — each position is all-in/all-out.

### `real_portfolio`
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| ticker | VARCHAR | |
| amount_invested | FLOAT | Dollars the user actually invested |
| entry_price | FLOAT | |
| shares | FLOAT | |
| entry_date | DATE | |
| notes | TEXT | Optional user notes |

**Lifecycle:** Real portfolio rows are never automatically modified or deleted by SELL signals. A `SELL` signal is advisory only — the user decides whether to act on it in real life. The user removes a holding via `DELETE /api/portfolio/real/{id}` when they have actually sold it. This preserves the audit trail.

### `portfolio_snapshots`
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| date | DATE | |
| portfolio_type | ENUM | paper, real |
| ticker | VARCHAR | |
| current_price | FLOAT | |
| gain_loss_dollars | FLOAT | |
| gain_loss_pct | FLOAT | |

### `app_settings`
| Column | Type | Notes |
|---|---|---|
| key | VARCHAR PK | Setting name |
| value | TEXT | JSON-encoded value |

Stores user-configurable settings. Initial rows: `auto_invest` (boolean, default true), `paper_investment_amount` (integer, default 1000).

### `sell_signals`
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| date | DATE | |
| ticker | VARCHAR | |
| portfolio_type | ENUM | paper, real |
| position_id | UUID FK | FK to `paper_portfolio.id` or `real_portfolio.id` depending on portfolio_type |
| signal | ENUM | HOLD, SELL, BUY_MORE |
| reasoning | TEXT | |

---

## Frontend

**Theme:** Dark background (#13111c), purple/indigo accents (#7c3aed), green for gains (#4ade80), red for losses (#f87171).

**Responsive design:** The web app is mobile-responsive. Layout adapts to small screens — tabs collapse to a bottom navigation bar on mobile, cards stack vertically, charts resize fluidly. Designed to work well in Safari/Chrome on iPhone as a stepping stone before the native app.

### Tab: Today's Picks (default)
- Header: date, time of last AI run, countdown to next run
- Pick cards showing: ticker, risk badge, reasoning, gain range, confidence bar
- Expandable card reveals: stock chart (yfinance data), "what if $1000 invested X months ago" calculator, source breakdown
- Manual auto-invest button per card (creates paper portfolio position)

### Tab: Portfolio
- Two columns: **Paper Portfolio** | **Real Holdings**
- Per position: ticker, entry price, current price, gain/loss $, gain/loss %, latest sell signal badge
- Total P&L summary at top of each column
- Form to add real holding: ticker, amount invested, entry price, entry date

### Tab: History
- Calendar date picker to browse past recommendation dates
- Shows that day's picks with actual performance since recommendation
- Search bar: type a ticker to see all historical recommendations for it

### Tab: Settings
- Toggle: auto-invest paper portfolio on morning picks (default: ON)
- Configure paper investment amount per pick (default: $1,000)

---

## API Endpoints

### Recommendations
| Method | Path | Description |
|---|---|---|
| GET | `/api/recommendations/today` | Today's picks |
| GET | `/api/recommendations?date=YYYY-MM-DD` | Picks for a specific date |
| GET | `/api/recommendations/ticker/{TICKER}` | All history for a ticker |
| POST | `/api/recommendations/run?type=morning\|evening` | Manually trigger a specific AI run |

### Portfolio
| Method | Path | Description |
|---|---|---|
| GET | `/api/portfolio/paper` | Open paper positions with live prices |
| GET | `/api/portfolio/real` | Real holdings |
| POST | `/api/portfolio/real` | Add a real holding |
| DELETE | `/api/portfolio/real/{id}` | Remove a real holding |
| POST | `/api/portfolio/paper/invest/{recommendation_id}` | Auto-invest $1000 into a pick |

### Signals
| Method | Path | Description |
|---|---|---|
| GET | `/api/signals/latest` | Latest evening signals for all holdings |

### Charts & Simulation
| Method | Path | Description |
|---|---|---|
| GET | `/api/chart/{ticker}?period=3mo` | OHLCV data (proxied from yfinance) |
| GET | `/api/simulate/{ticker}?months=6&amount=1000` | Historical "what if" simulation |

### Scheduler
| Method | Path | Description |
|---|---|---|
| GET | `/api/scheduler/status` | Next run times, last run status and outcome |

---

## Scheduler

APScheduler runs inside the FastAPI process:
- **6:00am ET daily** → scrape all sources → AI morning run → auto-invest paper picks → snapshot portfolio
- **7:00pm ET daily** → fetch current prices → AI evening run → generate sell signals → snapshot portfolio

Both jobs are idempotent: re-running a morning job on a date that already has picks overwrites them (deletes existing picks for that date and inserts fresh ones). Re-running an evening job overwrites sell signals for that date.

---

## Implementation Phases

The full system is designed here but will be built in phases. Each phase gets its own implementation plan:

1. **Backend foundation** — FastAPI project structure, PostgreSQL schema, yfinance integration, APScheduler setup
2. **Data pipeline + AI engine** — scrapers (Reddit, news, StockTwits), Claude integration, morning/evening jobs
3. **Portfolio tracking** — paper portfolio auto-invest, real portfolio CRUD, sell signal processing, daily snapshots
4. **Frontend** — React app, all four tabs, charts, history browser, settings

---

## Out of Scope (for this spec)

- Authentication / multi-user support
- Push notifications or alerts
- Actual brokerage integration (Alpaca, TD Ameritrade, etc.)
- React Native mobile app (future phase — same backend API, new UI layer)
- Crypto assets (can be added later if AI picks crypto tickers)
