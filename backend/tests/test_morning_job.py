# backend/tests/test_morning_job.py
import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from datetime import date

@pytest.mark.asyncio
@patch("app.services.morning_job.scrape_wsb")
@patch("app.services.morning_job.scrape_news")
@patch("app.services.morning_job.call_claude")
@patch("app.services.morning_job.parse_morning_response")
@patch("app.services.morning_job.get_current_price", return_value=500.0)
async def test_morning_job_saves_recommendations(
    mock_price, mock_parse, mock_claude, mock_news, mock_wsb, db_session
):
    mock_wsb.return_value = {"NVDA": {"mention_count": 50, "sentiment_score": 0.8}}
    mock_news.return_value = {"NVDA": {"mention_count": 10, "headlines": []}}
    mock_claude.return_value = "[]"
    mock_parse.return_value = [{
        "ticker": "NVDA", "risk_level": "LOW",
        "reasoning": "Strong AI narrative", "gain_range_min": 8.0,
        "gain_range_max": 15.0, "confidence": 8,
        "data_sources": {"reddit": 0.7, "news": 0.3}
    }]
    from app.services.morning_job import run_morning_job
    await run_morning_job(db_session)

    from sqlalchemy import select
    from app.models.recommendation import Recommendation
    result = await db_session.execute(select(Recommendation))
    recs = result.scalars().all()
    assert len(recs) == 1
    assert recs[0].ticker == "NVDA"
