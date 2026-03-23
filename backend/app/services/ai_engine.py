from __future__ import annotations

import json
import re

import anthropic

from app.config import settings

_client = None

def _get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    return _client

def build_morning_prompt(
    scraped_data: dict,
    existing_paper_tickers: list,
    existing_real_tickers: list,
) -> str:
    top_tickers = sorted(scraped_data.items(),
                         key=lambda x: x[1].get("mention_count", 0), reverse=True)[:30]
    ticker_lines = []
    for ticker, data in top_tickers:
        ticker_lines.append(
            f"- {ticker}: {data.get('mention_count', 0)} mentions, "
            f"sentiment={data.get('sentiment_score', 0):.2f}"
        )
    paper_str = ", ".join(existing_paper_tickers) or "none"
    real_str = ", ".join(existing_real_tickers) or "none"

    return f"""You are a stock analyst AI. Analyze the following data from Reddit/WSB, financial news, and StockTwits and give your top 3-7 stock picks for today.

TICKER SENTIMENT DATA (ranked by mentions):
{chr(10).join(ticker_lines)}

EXISTING PAPER PORTFOLIO (avoid re-recommending unless very high conviction): {paper_str}
USER'S REAL HOLDINGS (for context): {real_str}

Respond ONLY with a valid JSON array. Each element must have exactly these fields:
- ticker (string, uppercase)
- risk_level (one of: "LOW", "MEDIUM", "HIGH", "MEME")
- reasoning (string, 2-3 sentences citing specific data sources)
- gain_range_min (number, percent)
- gain_range_max (number, percent)
- confidence (integer 1-10)
- data_sources (object with keys like "reddit", "news", "stocktwits" and float values 0-1 summing to 1)

Example: [{{"ticker":"NVDA","risk_level":"LOW","reasoning":"...","gain_range_min":8.0,"gain_range_max":15.0,"confidence":8,"data_sources":{{"reddit":0.6,"news":0.4}}}}]"""

def _extract_json(text: str) -> str:
    """Extract JSON from response that may contain prose or markdown code blocks."""
    # Try fenced code block first
    match = re.search(r'```(?:json)?\s*([\s\S]+?)\s*```', text)
    if match:
        return match.group(1)
    # Try finding array directly
    match = re.search(r'\[[\s\S]+\]', text)
    if match:
        return match.group(0)
    return text

def parse_morning_response(raw: str) -> list:
    return json.loads(_extract_json(raw))

def build_evening_prompt(positions: list, news_summary: str) -> str:
    pos_lines = []
    for p in positions:
        pos_lines.append(
            f"- {p['ticker']} ({p['portfolio_type']}): entry=${p['entry_price']:.2f}, "
            f"current=${p['current_price']:.2f}, id={p['position_id']}"
        )
    return f"""You are a portfolio manager AI. Review these open positions and today's market context.

OPEN POSITIONS:
{chr(10).join(pos_lines)}

TODAY'S NEWS SUMMARY:
{news_summary[:2000]}

For each position, output a HOLD, SELL, or BUY_MORE signal.
Respond ONLY with a valid JSON array. Each element must have:
- position_id (string, from the list above)
- ticker (string)
- signal (one of: "HOLD", "SELL", "BUY_MORE")
- reasoning (string, 1-2 sentences)"""

def parse_evening_response(raw: str) -> list:
    return json.loads(_extract_json(raw))

def call_claude(prompt: str) -> str:
    client = _get_client()
    message = client.messages.create(
        model="claude-opus-4-6",
        max_tokens=4096,
        messages=[{"role": "user", "content": prompt}],
    )
    return message.content[0].text
