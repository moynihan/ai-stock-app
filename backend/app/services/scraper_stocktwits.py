import httpx


def get_stocktwits_sentiment(ticker: str) -> dict:
    """Fetch sentiment data for a ticker from StockTwits (no auth required)."""
    try:
        url = f"https://api.stocktwits.com/api/2/streams/symbol/{ticker}.json"
        resp = httpx.get(url, timeout=10)
        data = resp.json()
        messages = data.get("messages", [])
        bullish = sum(1 for m in messages
                      if m.get("entities", {}).get("sentiment", {}).get("basic") == "Bullish")
        bearish = sum(1 for m in messages
                      if m.get("entities", {}).get("sentiment", {}).get("basic") == "Bearish")
        watchlist_count = data.get("symbol", {}).get("watchlist_count", 0)
        return {
            "ticker": ticker,
            "bullish_count": bullish,
            "bearish_count": bearish,
            "total_messages": len(messages),
            "watchlist_count": watchlist_count,
            "sentiment_score": bullish / max(1, bullish + bearish),
        }
    except Exception:
        return {"ticker": ticker, "bullish_count": 0, "bearish_count": 0,
                "total_messages": 0, "watchlist_count": 0, "sentiment_score": 0.5}
