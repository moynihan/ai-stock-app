from __future__ import annotations

import uuid
from datetime import date
from enum import StrEnum

from sqlalchemy import Date, String, Text
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class SignalType(StrEnum):
    HOLD = "HOLD"
    SELL = "SELL"
    BUY_MORE = "BUY_MORE"


class PortfolioType(StrEnum):
    PAPER = "paper"
    REAL = "real"


class SellSignal(Base):
    __tablename__ = "sell_signals"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    ticker: Mapped[str] = mapped_column(String(10), nullable=False, index=True)
    portfolio_type: Mapped[PortfolioType] = mapped_column(SAEnum(PortfolioType, name="portfoliotype"))
    position_id: Mapped[str] = mapped_column(String, nullable=False)
    signal: Mapped[SignalType] = mapped_column(SAEnum(SignalType, name="signaltype"))
    reasoning: Mapped[str] = mapped_column(Text)
