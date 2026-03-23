import feedparser

from app.services.scraper_reddit import extract_tickers

NEWS_FEEDS = [
    "https://finance.yahoo.com/news/rssindex",
    "https://feeds.marketwatch.com/marketwatch/topstories/",
    "https://feeds.reuters.com/reuters/businessNews",
]

def scrape_news() -> dict:
    """Scrape financial news RSS feeds and extract ticker mentions."""
    results = {}
    for feed_url in NEWS_FEEDS:
        try:
            feed = feedparser.parse(feed_url)
            for entry in feed.entries[:30]:
                text = getattr(entry, "title", "") + " " + getattr(entry, "summary", "")
                tickers = extract_tickers(text)
                for ticker in set(tickers):
                    if ticker not in results:
                        results[ticker] = {"mention_count": 0, "headlines": []}
                    results[ticker]["mention_count"] += 1
                    results[ticker]["headlines"].append(getattr(entry, "title", "")[:120])
        except Exception:
            continue
    return results
