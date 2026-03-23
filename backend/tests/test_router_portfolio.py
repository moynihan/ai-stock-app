# backend/tests/test_router_portfolio.py
import pytest


@pytest.mark.asyncio
async def test_get_paper_portfolio_empty(client):
    resp = await client.get("/api/portfolio/paper")
    assert resp.status_code == 200
    assert resp.json() == []

@pytest.mark.asyncio
async def test_add_and_get_real_holding(client):
    payload = {"ticker": "AAPL", "amount_invested": 5000.0,
               "entry_price": 175.0, "shares": 28.57, "entry_date": "2024-01-15"}
    resp = await client.post("/api/portfolio/real", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["ticker"] == "AAPL"

    resp2 = await client.get("/api/portfolio/real")
    assert len(resp2.json()) == 1

@pytest.mark.asyncio
async def test_delete_real_holding(client):
    payload = {"ticker": "TSLA", "amount_invested": 2000.0,
               "entry_price": 200.0, "shares": 10.0, "entry_date": "2024-01-15"}
    add_resp = await client.post("/api/portfolio/real", json=payload)
    holding_id = add_resp.json()["id"]

    del_resp = await client.delete(f"/api/portfolio/real/{holding_id}")
    assert del_resp.status_code == 200

    resp = await client.get("/api/portfolio/real")
    assert resp.json() == []
