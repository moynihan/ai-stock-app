from unittest.mock import MagicMock, patch

from app.services.scraper_news import scrape_news


@patch("app.services.scraper_news.feedparser.parse")
def test_scrape_news_extracts_tickers(mock_parse):
    mock_parse.return_value = MagicMock(entries=[
        MagicMock(title="NVIDIA stock surges on AI demand", summary="NVDA up 5%"),
        MagicMock(title="Apple earnings beat expectations", summary="AAPL reports record revenue"),
    ])
    result = scrape_news()
    # Should extract tickers from at least one of the feeds
    tickers_found = list(result.keys())
    assert len(tickers_found) > 0
