# backend/app/routers/portfolio.py
from __future__ import annotations

import asyncio
from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.portfolio import PaperPosition, PositionStatus, RealPosition
from app.services.stock_data import get_current_price

router = APIRouter(prefix="/portfolio", tags=["portfolio"])

class RealHoldingIn(BaseModel):
    ticker: str
    amount_invested: float
    entry_price: float
    shares: float
    entry_date: date
    notes: str = ""

@router.get("/paper")
async def get_paper_portfolio(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(PaperPosition).where(PaperPosition.status == PositionStatus.OPEN))
    positions = result.scalars().all()
    out = []
    for p in positions:
        try:
            current = await asyncio.to_thread(get_current_price, p.ticker)
        except Exception:
            current = p.entry_price
        gain_dollars = (current - p.entry_price) * p.shares
        gain_pct = ((current - p.entry_price) / p.entry_price * 100) if p.entry_price else 0.0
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
            current = await asyncio.to_thread(get_current_price, p.ticker)
        except Exception:
            current = p.entry_price
        gain_dollars = (current - p.entry_price) * p.shares
        gain_pct = ((current - p.entry_price) / p.entry_price * 100) if p.entry_price else 0.0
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
        entry_date=body.entry_date, notes=body.notes,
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

    rec_result = await db.execute(
        select(Recommendation).where(Recommendation.id == recommendation_id))
    rec = rec_result.scalar_one_or_none()
    if not rec:
        raise HTTPException(status_code=404, detail="Recommendation not found")

    amount_result = await db.execute(
        select(AppSetting).where(AppSetting.key == "paper_investment_amount"))
    amount_setting = amount_result.scalar_one_or_none()
    amount = float(amount_setting.value) if amount_setting else 1000.0

    price = await asyncio.to_thread(get_current_price, rec.ticker)
    position = PaperPosition(
        ticker=rec.ticker, entry_date=date.today(),
        entry_price=price, shares=round(amount / price, 6),
        recommendation_id=recommendation_id,
    )
    db.add(position)
    await db.commit()
    return {"id": position.id, "ticker": position.ticker, "shares": position.shares}
