# backend/tests/test_router_recommendations.py
from datetime import date

import pytest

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
