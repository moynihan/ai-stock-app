import pytest
from unittest.mock import patch, MagicMock
from app.services.ai_engine import (
    build_morning_prompt, parse_morning_response,
    build_evening_prompt, parse_evening_response,
)

def test_build_morning_prompt_includes_tickers():
    scraped = {"NVDA": {"mention_count": 50, "sentiment_score": 0.8}}
    existing_paper = ["GME"]
    prompt = build_morning_prompt(scraped, existing_paper, [])
    assert "NVDA" in prompt
    assert "GME" in prompt

def test_parse_morning_response_valid_json():
    raw = '''[
      {"ticker": "NVDA", "risk_level": "LOW", "reasoning": "Strong AI demand",
       "gain_range_min": 8.0, "gain_range_max": 15.0, "confidence": 8,
       "data_sources": {"reddit": 0.6, "news": 0.4}}
    ]'''
    picks = parse_morning_response(raw)
    assert len(picks) == 1
    assert picks[0]["ticker"] == "NVDA"
    assert picks[0]["confidence"] == 8

def test_parse_morning_response_extracts_json_from_prose():
    raw = 'Here are my picks:\n```json\n[{"ticker":"AAPL","risk_level":"LOW","reasoning":"test","gain_range_min":5.0,"gain_range_max":10.0,"confidence":7,"data_sources":{}}]\n```'
    picks = parse_morning_response(raw)
    assert picks[0]["ticker"] == "AAPL"

def test_parse_evening_response_valid():
    raw = '[{"position_id":"abc","ticker":"NVDA","signal":"HOLD","reasoning":"Still bullish"}]'
    signals = parse_evening_response(raw)
    assert signals[0]["signal"] == "HOLD"
