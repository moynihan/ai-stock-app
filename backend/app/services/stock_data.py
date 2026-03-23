from __future__ import annotations

import yfinance as yf
import pandas as pd
from datetime import date, timedelta
from typing import Any, Dict, List


def get_current_price(ticker: str) -> float:
    t = yf.Ticker(ticker)
    return float(t.fast_info.last_price)


def get_ohlcv(ticker: str, period: str = "3mo") -> List[Dict[str, Any]]:
    df = yf.download(ticker, period=period, auto_adjust=True, progress=False)
    if df.empty:
        return []
    # Flatten MultiIndex columns if present (newer yfinance versions)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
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


def get_historical_return(ticker: str, months: int, amount: float) -> Dict[str, Any]:
    end = date.today()
    start = end - timedelta(days=months * 30)
    df = yf.download(ticker, start=start.isoformat(), end=end.isoformat(),
                     auto_adjust=True, progress=False)
    if df.empty or len(df) < 2:
        return {"error": "insufficient data"}
    # Flatten MultiIndex columns if present (newer yfinance versions)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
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
