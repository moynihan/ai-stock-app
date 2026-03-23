# backend/tests/test_router_settings.py
import pytest


@pytest.mark.asyncio
async def test_get_settings_returns_defaults(client):
    resp = await client.get("/api/settings")
    assert resp.status_code == 200
    data = resp.json()
    assert data["auto_invest"] == "true"
    assert data["paper_investment_amount"] == "1000"

@pytest.mark.asyncio
async def test_update_setting(client):
    resp = await client.patch("/api/settings", json={"key": "auto_invest", "value": "false"})
    assert resp.status_code == 200
    resp2 = await client.get("/api/settings")
    assert resp2.json()["auto_invest"] == "false"
