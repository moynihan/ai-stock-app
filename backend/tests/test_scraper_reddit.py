import pytest
from unittest.mock import patch, MagicMock
from app.services.scraper_reddit import scrape_wsb, extract_tickers

def test_extract_tickers():
    text = "I'm buying NVDA and AAPL calls. $GME to the moon! Also looking at MSFT."
    tickers = extract_tickers(text)
    assert "NVDA" in tickers
    assert "AAPL" in tickers
    assert "GME" in tickers
    assert "MSFT" in tickers

def test_extract_tickers_filters_common_words():
    text = "THE CEO said IT was A good day FOR the stock"
    tickers = extract_tickers(text)
    assert "THE" not in tickers
    assert "FOR" not in tickers
    assert "CEO" not in tickers

@patch("app.services.scraper_reddit.praw.Reddit")
def test_scrape_wsb_returns_ticker_scores(mock_reddit_class):
    mock_reddit = MagicMock()
    mock_reddit_class.return_value = mock_reddit
    mock_sub = MagicMock()
    mock_reddit.subreddit.return_value = mock_sub

    post = MagicMock()
    post.title = "NVDA is going to moon, buying calls"
    post.selftext = "NVDA has great earnings, also looking at AMD"
    post.score = 1000
    post.num_comments = 200
    mock_sub.hot.return_value = [post]

    result = scrape_wsb()
    assert "NVDA" in result
    assert result["NVDA"]["mention_count"] >= 2
    assert result["NVDA"]["sentiment_score"] >= 0
