# backend/app/routers/charts.py
from __future__ import annotations

import asyncio

from fastapi import APIRouter, HTTPException, Query

from app.services.stock_data import get_historical_return, get_ohlcv

router = APIRouter(tags=["charts"])

@router.get("/chart/{ticker}")
async def get_chart(ticker: str, period: str = Query(default="3mo")):
    return await asyncio.to_thread(get_ohlcv, ticker.upper(), period)

@router.get("/simulate/{ticker}")
async def simulate(ticker: str, months: int = Query(default=6), amount: float = Query(default=1000)):
    result = await asyncio.to_thread(get_historical_return, ticker.upper(), months, amount)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result
