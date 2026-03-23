from __future__ import annotations

import uuid
from datetime import date

from sqlalchemy import Date, Float, String
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.signal import PortfolioType


class PortfolioSnapshot(Base):
    __tablename__ = "portfolio_snapshots"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    portfolio_type: Mapped[PortfolioType] = mapped_column(SAEnum(PortfolioType, name="portfoliotype", create_constraint=False))
    ticker: Mapped[str] = mapped_column(String(10), nullable=False)
    current_price: Mapped[float] = mapped_column(Float)
    gain_loss_dollars: Mapped[float] = mapped_column(Float)
    gain_loss_pct: Mapped[float] = mapped_column(Float)
