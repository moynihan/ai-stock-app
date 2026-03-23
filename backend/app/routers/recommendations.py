# backend/app/routers/recommendations.py
from __future__ import annotations

from datetime import date

from fastapi import APIRouter, BackgroundTasks, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.recommendation import Recommendation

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
    from app.scheduler import _evening_wrapper, _morning_wrapper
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
        "created_at": r.created_at.isoformat() if r.created_at else None,
    }
