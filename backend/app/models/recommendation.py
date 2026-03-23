from __future__ import annotations

import uuid
import enum
from datetime import date, datetime
from sqlalchemy import String, Float, Integer, Date, DateTime, Text, Enum as SAEnum, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class RiskLevel(str, enum.Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    MEME = "MEME"


class Recommendation(Base):
    __tablename__ = "recommendations"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    ticker: Mapped[str] = mapped_column(String(10), nullable=False, index=True)
    risk_level: Mapped[RiskLevel] = mapped_column(SAEnum(RiskLevel, name="risklevel"))
    reasoning: Mapped[str] = mapped_column(Text)
    gain_range_min: Mapped[float] = mapped_column(Float)
    gain_range_max: Mapped[float] = mapped_column(Float)
    confidence: Mapped[int] = mapped_column(Integer)
    data_sources: Mapped[dict] = mapped_column(JSONB, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
