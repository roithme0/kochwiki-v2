from __future__ import annotations

from datetime import date
from decimal import Decimal
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    ForeignKey,
    Numeric,
    String,
    UniqueConstraint,
    column,
    or_,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from app.core.urls import validate_http_url
from app.foodstuffs.config import NUTRITION_PRECISION, NUTRITION_SCALE
from app.infrastructure.database.base import Base

if TYPE_CHECKING:
    from app.foodstuffs.models.foodstuff import Foodstuff


class NutrientKey(StrEnum):
    KCAL = "kcal"
    CARBS = "carbs"
    PROTEIN = "protein"
    FAT = "fat"
    FIBER = "fiber"


class CitationCategory(StrEnum):
    MANUFACTURER = "manufacturer"
    RETAILER = "retailer"
    THIRD_PARTY = "third_party"


class FoodstuffNutrient(Base):
    __tablename__ = "foodstuff_nutrient"
    __table_args__ = (
        UniqueConstraint("foodstuff_id", "nutrient", name="uq_foodstuff_nutrient"),
        CheckConstraint(
            column("nutrient").in_([nutrient.value for nutrient in NutrientKey]),
            name="ck_foodstuff_nutrient_key",
        ),
        CheckConstraint(
            "value >= 0 AND value <> 'NaN'::numeric", name="ck_foodstuff_nutrient_value"
        ),
        CheckConstraint(
            or_(
                column("source_category").is_(None),
                column("source_category").in_(
                    [category.value for category in CitationCategory]
                ),
            ),
            name="ck_foodstuff_nutrient_category",
        ),
        CheckConstraint(
            """
            (
                source_url IS NULL
                AND source_consulted_on IS NULL
                AND source_category IS NULL
                AND is_estimate IS NULL
            ) OR (
                source_url IS NOT NULL
                AND source_consulted_on IS NOT NULL
                AND source_category IS NOT NULL
                AND is_estimate IS NOT NULL
            )
            """,
            name="ck_foodstuff_nutrient_citation_complete",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    foodstuff_id: Mapped[int] = mapped_column(
        ForeignKey("foodstuff.id", ondelete="CASCADE"), nullable=False
    )
    nutrient: Mapped[str] = mapped_column(String(10), nullable=False)
    value: Mapped[Decimal] = mapped_column(
        Numeric(NUTRITION_PRECISION, NUTRITION_SCALE), nullable=False
    )
    source_url: Mapped[str | None] = mapped_column(String, nullable=True)
    source_consulted_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    source_category: Mapped[str | None] = mapped_column(String(20), nullable=True)
    is_estimate: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    foodstuff: Mapped[Foodstuff] = relationship(back_populates="nutrients")

    @validates("source_url")
    def validate_source_url(self, key: str, value: str | None) -> str | None:
        if value is not None:
            validate_http_url(value)
        return value

    @validates("source_consulted_on")
    def validate_consulted_on(self, key: str, value: date | None) -> date | None:
        if value is not None and type(value) is not date:
            raise ValueError("source_consulted_on must be a calendar date")
        return value

    @validates("source_category")
    def validate_category(self, key: str, value: str | None) -> str | None:
        if value is not None and value not in CitationCategory:
            raise ValueError("Invalid source category")
        return value

    @validates("is_estimate")
    def validate_estimate(self, key: str, value: bool | None) -> bool | None:
        if value is not None and type(value) is not bool:
            raise ValueError("is_estimate must be a boolean")
        return value
