# backend/app/services/morning_job.py
from __future__ import annotations

from datetime import date

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.portfolio import PaperPosition, PositionStatus, RealPosition
from app.models.recommendation import Recommendation, RiskLevel
from app.models.settings import AppSetting
from app.services.ai_engine import build_morning_prompt, call_claude, parse_morning_response
from app.services.scraper_news import scrape_news
from app.services.scraper_reddit import scrape_wsb
from app.services.stock_data import get_current_price


async def run_morning_job(db: AsyncSession) -> list:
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
    all_ticker_keys = set(wsb_data.keys()) | set(news_data.keys())
    merged = {}
    for ticker in all_ticker_keys:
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
