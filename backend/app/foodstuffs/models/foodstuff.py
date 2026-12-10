from __future__ import annotations

from collections.abc import Iterable
from decimal import Decimal
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    Enum,
    ForeignKey,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from app.core.nutrition import MIN_NUTRITION_VALUE, NutritionField
from app.foodstuffs.config import (
    BRAND_MAX_LENGTH,
    BRAND_MIN_LENGTH,
    DETAILS_MAX_LENGTH,
    DETAILS_MIN_LENGTH,
    NAME_MAX_LENGTH,
    NAME_MIN_LENGTH,
    NUTRITION_PRECISION,
    NUTRITION_SCALE,
)
from app.foodstuffs.models.category import FoodstuffCategory
from app.foodstuffs.models.unit import Unit
from app.foodstuffs.normalization import (
    normalize_foodstuff_name,
    normalize_foodstuff_optional_text,
)
from app.infrastructure.database.base import Base
from app.infrastructure.database.text_constraints import min_trimmed_length_check

if TYPE_CHECKING:
    from app.recipes.models.recipe import Ingredient


class Foodstuff(Base):
    __tablename__ = "foodstuff"
    __table_args__ = (
        CheckConstraint(
            min_trimmed_length_check("name", NAME_MIN_LENGTH),
            name="ck_foodstuff_name_nonblank",
        ),
        CheckConstraint(
            f"brand IS NULL OR {min_trimmed_length_check('brand', BRAND_MIN_LENGTH)}",
            name="ck_foodstuff_brand_nonblank",
        ),
        CheckConstraint(
            f"details IS NULL OR {min_trimmed_length_check('details', DETAILS_MIN_LENGTH)}",
            name="ck_foodstuff_details_nonblank",
        ),
        UniqueConstraint(
            "owner_id",
            "name",
            "brand",
            name="uq_foodstuff_owner_name_brand",
            postgresql_nulls_not_distinct=True,
        ),
        CheckConstraint(
            f"kcal IS NULL OR kcal >= {MIN_NUTRITION_VALUE}",
            name="ck_foodstuff_kcal_nonnegative",
        ),
        CheckConstraint(
            f"carbs IS NULL OR carbs >= {MIN_NUTRITION_VALUE}",
            name="ck_foodstuff_carbs_nonnegative",
        ),
        CheckConstraint(
            f"protein IS NULL OR protein >= {MIN_NUTRITION_VALUE}",
            name="ck_foodstuff_protein_nonnegative",
        ),
        CheckConstraint(
            f"fat IS NULL OR fat >= {MIN_NUTRITION_VALUE}",
            name="ck_foodstuff_fat_nonnegative",
        ),
        CheckConstraint(
            f"fiber IS NULL OR fiber >= {MIN_NUTRITION_VALUE}",
            name="ck_foodstuff_fiber_nonnegative",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(
        ForeignKey("user.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    image_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("image_asset.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(NAME_MAX_LENGTH), nullable=False)
    brand: Mapped[str | None] = mapped_column(String(BRAND_MAX_LENGTH), nullable=True)
    details: Mapped[str | None] = mapped_column(
        String(DETAILS_MAX_LENGTH), nullable=True
    )
    unit: Mapped[Unit] = mapped_column(Enum(Unit, name="unit_enum"), nullable=False)
    category: Mapped[FoodstuffCategory | None] = mapped_column(
        Enum(FoodstuffCategory, name="foodstuff_category_enum"), nullable=True
    )
    kcal: Mapped[Decimal | None] = mapped_column(
        Numeric(NUTRITION_PRECISION, NUTRITION_SCALE), nullable=True
    )
    carbs: Mapped[Decimal | None] = mapped_column(
        Numeric(NUTRITION_PRECISION, NUTRITION_SCALE), nullable=True
    )
    protein: Mapped[Decimal | None] = mapped_column(
        Numeric(NUTRITION_PRECISION, NUTRITION_SCALE), nullable=True
    )
    fat: Mapped[Decimal | None] = mapped_column(
        Numeric(NUTRITION_PRECISION, NUTRITION_SCALE), nullable=True
    )
    fiber: Mapped[Decimal | None] = mapped_column(
        Numeric(NUTRITION_PRECISION, NUTRITION_SCALE), nullable=True
    )
    ingredients: Mapped[list[Ingredient]] = relationship(back_populates="foodstuff")

    # Consider enforcing normalization in the database with constraints or triggers.
    @validates("name")
    def normalize_name(self, key: str, value: str) -> str:
        return normalize_foodstuff_name(value)

    # Consider enforcing normalization in the database with constraints or triggers.
    @validates("brand", "details")
    def normalize_optional_text(self, key: str, value: str | None) -> str | None:
        return normalize_foodstuff_optional_text(value)

    def fill_missing_nutrition(
        self, values: Iterable[tuple[NutritionField, Decimal]]
    ) -> tuple[list[NutritionField], list[NutritionField]]:
        applied: list[NutritionField] = []
        retained: list[NutritionField] = []
        for name, value in values:
            if getattr(self, name) is None:
                setattr(self, name, value)
                applied.append(name)
            else:
                retained.append(name)
        return applied, retained
