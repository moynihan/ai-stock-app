# backend/app/routers/signals.py
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.signal import SellSignal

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
