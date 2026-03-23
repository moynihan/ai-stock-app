from __future__ import annotations

import re

import praw

from app.config import settings

# Known common English words / abbreviations that look like tickers — filtered out
_STOPWORDS = {
    "A", "I", "AM", "AN", "AS", "AT", "BE", "BY", "DO", "GO", "HE", "IF",
    "IN", "IS", "IT", "ME", "MY", "NO", "OF", "OK", "ON", "OR", "SO", "TO",
    "UP", "US", "WE", "ALL", "AND", "ARE", "BUT", "CAN", "CEO", "CTO", "CFO",
    "DID", "ETF", "EPS", "FOR", "GET", "GOT", "HAD", "HAS", "HIM", "HIS",
    "HOW", "ITS", "LET", "NEW", "NOT", "NOW", "OLD", "ONE", "OUR", "OUT",
    "PUT", "SAY", "SHE", "THE", "TOO", "TWO", "WAS", "WHO", "WHY", "YET",
    "YOU", "YOLO", "DD", "WSB", "IMO", "LOL", "TBH", "FYI", "OP", "OG",
    "ATH", "ATL", "YTD", "IPO", "SPY", "QQQ", "IWM", "VIX", "SPAC",
}

_TICKER_RE = re.compile(r'\b\$?([A-Z]{2,5})\b')


def extract_tickers(text: str) -> list:
    """Extract potential stock tickers from text."""
    matches = _TICKER_RE.findall(text)
    return [m for m in matches if m not in _STOPWORDS]


def _sentiment_from_score(score: int, num_comments: int) -> float:
    """Normalize Reddit post engagement to 0-1 sentiment score."""
    return min(1.0, (score + num_comments * 2) / 5000)


def scrape_wsb(limit: int = 100) -> dict:
    """
    Scrape WSB hot posts and return ticker mention data.
    Returns: {TICKER: {mention_count, sentiment_score, posts}}
    """
    reddit = praw.Reddit(
        client_id=settings.reddit_client_id,
        client_secret=settings.reddit_client_secret,
        user_agent=settings.reddit_user_agent,
    )
    results = {}
    for post in reddit.subreddit("wallstreetbets").hot(limit=limit):
        tickers = extract_tickers(post.title + " " + (post.selftext or ""))
        sentiment = _sentiment_from_score(post.score, post.num_comments)
        seen_in_post = set()
        for ticker in tickers:
            if ticker not in results:
                results[ticker] = {"mention_count": 0, "sentiment_score": 0.0, "posts": []}
            results[ticker]["mention_count"] += 1
            results[ticker]["sentiment_score"] = max(results[ticker]["sentiment_score"], sentiment)
            if ticker not in seen_in_post:
                results[ticker]["posts"].append(post.title[:100])
                seen_in_post.add(ticker)
    return results
