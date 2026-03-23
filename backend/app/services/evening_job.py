# backend/app/services/evening_job.py
from __future__ import annotations

from datetime import date

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.portfolio import PaperPosition, PositionStatus, RealPosition
from app.models.signal import PortfolioType, SellSignal, SignalType
from app.models.snapshot import PortfolioSnapshot
from app.services.ai_engine import build_evening_prompt, call_claude, parse_evening_response
from app.services.scraper_news import scrape_news
from app.services.stock_data import get_current_price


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
    price_cache = {}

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
        # Determine portfolio type for this signal
        matching_pos = next(
            (p for p in positions_for_claude if p["position_id"] == sig_data["position_id"]),
            None
        )
        ptype = PortfolioType(matching_pos["portfolio_type"]) if matching_pos else PortfolioType.PAPER

        signal = SellSignal(
            date=today, ticker=sig_data["ticker"],
            portfolio_type=ptype,
            position_id=sig_data["position_id"],
            signal=SignalType(sig_data["signal"]),
            reasoning=sig_data["reasoning"],
        )
        db.add(signal)

        # Auto-close paper positions on SELL
        if signal.signal == SignalType.SELL and signal.portfolio_type == PortfolioType.PAPER:
            paper_pos = next(
                (p for p in paper_positions if p.id == sig_data["position_id"]), None)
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
