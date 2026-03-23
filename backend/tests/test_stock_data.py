import pytest
from unittest.mock import patch, MagicMock
import pandas as pd
from app.services.stock_data import get_current_price, get_ohlcv, get_historical_return

@patch("app.services.stock_data.yf.Ticker")
def test_get_current_price(mock_ticker):
    mock_ticker.return_value.fast_info.last_price = 150.25
    price = get_current_price("AAPL")
    assert price == 150.25

@patch("app.services.stock_data.yf.download")
def test_get_ohlcv(mock_download):
    mock_download.return_value = pd.DataFrame({
        "Open": [100.0], "High": [105.0], "Low": [99.0],
        "Close": [103.0], "Volume": [1000000]
    }, index=pd.to_datetime(["2024-01-01"]))
    result = get_ohlcv("AAPL", period="1mo")
    assert len(result) == 1
    assert result[0]["close"] == 103.0

@patch("app.services.stock_data.yf.download")
def test_get_historical_return(mock_download):
    mock_download.return_value = pd.DataFrame({
        "Close": [100.0, 150.0]
    }, index=pd.to_datetime(["2024-01-01", "2024-07-01"]))
    result = get_historical_return("AAPL", months=6, amount=1000)
    assert result["gain_dollars"] == pytest.approx(500.0)
    assert result["gain_pct"] == pytest.approx(50.0)
