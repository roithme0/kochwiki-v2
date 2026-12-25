from __future__ import annotations

from collections.abc import Iterable
from decimal import ROUND_HALF_UP, Decimal
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    Enum,
    ForeignKey,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from app.core.nutrition import NutritionField
from app.foodstuffs.config import (
    BRAND_MAX_LENGTH,
    BRAND_MIN_LENGTH,
    DETAILS_MAX_LENGTH,
    DETAILS_MIN_LENGTH,
    NAME_MAX_LENGTH,
    NAME_MIN_LENGTH,
)
from app.foodstuffs.models.category import FoodstuffCategory
from app.foodstuffs.models.foodstuff_nutrient import FoodstuffNutrient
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
    nutrients: Mapped[list[FoodstuffNutrient]] = relationship(
        back_populates="foodstuff", cascade="all, delete-orphan", lazy="selectin"
    )

    def _get_nutrient(self, name: NutritionField) -> FoodstuffNutrient | None:
        return next((row for row in self.nutrients if row.nutrient == name), None)

    def _get_nutrient_value(self, name: NutritionField) -> Decimal | None:
        row = self._get_nutrient(name)
        return row.value if row is not None else None

    def _set_nutrient(self, name: NutritionField, value: Decimal | None) -> None:
        row = self._get_nutrient(name)
        if value is None:
            if row is not None:
                self.nutrients.remove(row)
            return
        value = Decimal(str(value)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
        if row is None:
            self.nutrients.append(FoodstuffNutrient(nutrient=name, value=value))
        elif row.value != value:
            row.value = value
            row.source_url = None
            row.source_consulted_on = None
            row.source_category = None
            row.is_estimate = None

    @property
    def kcal(self) -> Decimal | None:
        return self._get_nutrient_value("kcal")

    @kcal.setter
    def kcal(self, value: Decimal | None) -> None:
        self._set_nutrient("kcal", value)

    @property
    def carbs(self) -> Decimal | None:
        return self._get_nutrient_value("carbs")

    @carbs.setter
    def carbs(self, value: Decimal | None) -> None:
        self._set_nutrient("carbs", value)

    @property
    def protein(self) -> Decimal | None:
        return self._get_nutrient_value("protein")

    @protein.setter
    def protein(self, value: Decimal | None) -> None:
        self._set_nutrient("protein", value)

    @property
    def fat(self) -> Decimal | None:
        return self._get_nutrient_value("fat")

    @fat.setter
    def fat(self, value: Decimal | None) -> None:
        self._set_nutrient("fat", value)

    @property
    def fiber(self) -> Decimal | None:
        return self._get_nutrient_value("fiber")

    @fiber.setter
    def fiber(self, value: Decimal | None) -> None:
        self._set_nutrient("fiber", value)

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
