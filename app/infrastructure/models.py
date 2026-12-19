"""Persistence model for a profession alternative."""

from datetime import datetime

from sqlalchemy import DateTime, Float, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database import Base


class Profession(Base):
    __tablename__ = "professions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    example_tasks: Mapped[str] = mapped_column(Text, nullable=False)
    education_path: Mapped[str] = mapped_column(Text, nullable=False)

    # Exactly seven decision criteria used by Fuzzy TOPSIS.
    salary_k_rub: Mapped[float] = mapped_column(Float, nullable=False)
    demand_score: Mapped[float] = mapped_column(Float, nullable=False)
    growth_score: Mapped[float] = mapped_column(Float, nullable=False)
    creativity_score: Mapped[float] = mapped_column(Float, nullable=False)
    remote_score: Mapped[float] = mapped_column(Float, nullable=False)
    work_life_score: Mapped[float] = mapped_column(Float, nullable=False)
    education_years: Mapped[float] = mapped_column(Float, nullable=False)

    data_note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
