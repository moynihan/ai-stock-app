from unittest.mock import patch

from app.services.scraper_stocktwits import get_stocktwits_sentiment


@patch("app.services.scraper_stocktwits.httpx.get")
def test_get_stocktwits_sentiment(mock_get):
    mock_get.return_value.json.return_value = {
        "symbol": {"symbol": "NVDA", "watchlist_count": 50000},
        "messages": [
            {"body": "NVDA to the moon!", "entities": {"sentiment": {"basic": "Bullish"}}},
            {"body": "Selling NVDA here", "entities": {"sentiment": {"basic": "Bearish"}}},
        ]
    }
    mock_get.return_value.status_code = 200
    result = get_stocktwits_sentiment("NVDA")
    assert result["ticker"] == "NVDA"
    assert "bullish_count" in result
    assert result["bullish_count"] == 1
