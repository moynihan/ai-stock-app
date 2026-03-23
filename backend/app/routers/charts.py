# backend/app/routers/charts.py
from __future__ import annotations
from fastapi import APIRouter, Query
from app.services.stock_data import get_ohlcv, get_historical_return

router = APIRouter(tags=["charts"])

@router.get("/chart/{ticker}")
async def get_chart(ticker: str, period: str = Query(default="3mo")):
    return get_ohlcv(ticker.upper(), period=period)

@router.get("/simulate/{ticker}")
async def simulate(ticker: str, months: int = Query(default=6), amount: float = Query(default=1000)):
    return get_historical_return(ticker.upper(), months=months, amount=amount)
