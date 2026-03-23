from __future__ import annotations

import uuid
import enum
from datetime import date
from typing import Optional
from sqlalchemy import String, Float, Date, Text, Enum as SAEnum, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class PositionStatus(str, enum.Enum):
    OPEN = "OPEN"
    CLOSED = "CLOSED"


class PaperPosition(Base):
    __tablename__ = "paper_portfolio"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    ticker: Mapped[str] = mapped_column(String(10), nullable=False, index=True)
    entry_date: Mapped[date] = mapped_column(Date, nullable=False)
    entry_price: Mapped[float] = mapped_column(Float, nullable=False)
    shares: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[PositionStatus] = mapped_column(SAEnum(PositionStatus, name="positionstatus"), default=PositionStatus.OPEN, insert_default=PositionStatus.OPEN)

    def __init__(self, **kwargs):
        kwargs.setdefault("status", PositionStatus.OPEN)
        super().__init__(**kwargs)
    close_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    close_price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    recommendation_id: Mapped[Optional[str]] = mapped_column(String, ForeignKey("recommendations.id"), nullable=True)


class RealPosition(Base):
    __tablename__ = "real_portfolio"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    ticker: Mapped[str] = mapped_column(String(10), nullable=False, index=True)
    amount_invested: Mapped[float] = mapped_column(Float, nullable=False)
    entry_price: Mapped[float] = mapped_column(Float, nullable=False)
    shares: Mapped[float] = mapped_column(Float, nullable=False)
    entry_date: Mapped[date] = mapped_column(Date, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
