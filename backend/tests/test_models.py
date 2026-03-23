# backend/tests/test_models.py
import pytest
from datetime import date
from app.models.recommendation import Recommendation, RiskLevel
from app.models.portfolio import PaperPosition, RealPosition, PositionStatus
from app.models.signal import SellSignal, SignalType, PortfolioType
from app.models.snapshot import PortfolioSnapshot
from app.models.settings import AppSetting

def test_recommendation_model_fields():
    r = Recommendation(
        date=date.today(), ticker="NVDA", risk_level=RiskLevel.LOW,
        reasoning="test", gain_range_min=8.0, gain_range_max=15.0,
        confidence=8, data_sources={"reddit": 0.6, "news": 0.4}
    )
    assert r.ticker == "NVDA"
    assert r.risk_level == RiskLevel.LOW

def test_paper_position_model_fields():
    p = PaperPosition(ticker="NVDA", entry_date=date.today(),
                      entry_price=500.0, shares=2.0)
    assert p.status == PositionStatus.OPEN
