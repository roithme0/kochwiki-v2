from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Numeric,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.database.base import Base
from app.infrastructure.database.text_constraints import min_trimmed_length_check
from app.recipes.config import (
    INGREDIENT_AMOUNT_EXCLUSIVE_MIN,
    INGREDIENT_AMOUNT_PRECISION,
    INGREDIENT_AMOUNT_SCALE,
    MAX_INGREDIENT_INDEX,
    MAX_NAME_LENGTH,
    MAX_PREPTIME_MINUTES,
    MAX_SERVINGS,
    MAX_STEP_DESCRIPTION_LENGTH,
    MAX_STEP_INDEX,
    MIN_INGREDIENT_INDEX,
    MIN_NAME_LENGTH,
    MIN_PREPTIME_MINUTES,
    MIN_SERVINGS,
    MIN_STEP_DESCRIPTION_LENGTH,
    MIN_STEP_INDEX,
)
from app.recipes.models.version_state import RecipeVersionState
from app.recipes.services.nutrition import NutritionSummary, nutrition_per_serving

if TYPE_CHECKING:
    from app.foodstuffs.models.foodstuff import Foodstuff
    from app.images.models import ImageAsset


class RecipeLineage(Base):
    __tablename__ = "recipe_lineage"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    owner_id: Mapped[int] = mapped_column(
        ForeignKey("user.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    versions: Mapped[list[RecipeVersion]] = relationship(
        back_populates="lineage", cascade="all, delete-orphan"
    )


class RecipeVersion(Base):
    __tablename__ = "recipe_version"
    __table_args__ = (
        CheckConstraint(
            min_trimmed_length_check("name", MIN_NAME_LENGTH),
            name="ck_recipe_version_name_nonblank",
        ),
        CheckConstraint(
            f"servings >= {MIN_SERVINGS}", name="ck_recipe_version_servings_positive"
        ),
        CheckConstraint(
            f"servings <= {MAX_SERVINGS}", name="ck_recipe_version_servings_max"
        ),
        CheckConstraint(
            f"preptime >= {MIN_PREPTIME_MINUTES}",
            name="ck_recipe_version_preptime_positive",
        ),
        CheckConstraint(
            f"preptime <= {MAX_PREPTIME_MINUTES}", name="ck_recipe_version_preptime_max"
        ),
        Index(
            "uq_recipe_version_active",
            "lineage_id",
            unique=True,
            postgresql_where=text("state = 'active'"),
        ),
    )

    version_id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    lineage_id: Mapped[UUID] = mapped_column(
        ForeignKey("recipe_lineage.id", ondelete="CASCADE"), nullable=False
    )
    state: Mapped[RecipeVersionState] = mapped_column(
        Enum(
            RecipeVersionState,
            name="recipe_version_state_enum",
            values_callable=lambda states: [state.value for state in states],
        ),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )
    last_modified: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(MAX_NAME_LENGTH), nullable=False)
    servings: Mapped[int] = mapped_column(nullable=False)
    preptime: Mapped[int | None] = mapped_column(nullable=True)
    image_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("image_asset.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    image: Mapped[ImageAsset | None] = relationship(viewonly=True)
    ingredients: Mapped[list[Ingredient]] = relationship(
        back_populates="recipe_version",
        cascade="all, delete-orphan",
        order_by="Ingredient.index",
    )
    steps: Mapped[list[Step]] = relationship(
        back_populates="recipe_version",
        cascade="all, delete-orphan",
        order_by="Step.index",
    )
    lineage: Mapped[RecipeLineage] = relationship(back_populates="versions")

    def nutrition_per_serving(self) -> NutritionSummary:
        return nutrition_per_serving(self.ingredients, self.servings)


class Ingredient(Base):
    __tablename__ = "ingredient"
    __table_args__ = (
        UniqueConstraint(
            "foodstuff_id", "recipe_version_id", name="uq_ingredient_foodstuff_recipe"
        ),
        UniqueConstraint(
            "recipe_version_id", "index", name="uq_ingredient_recipe_index"
        ),
        CheckConstraint(
            f'"index" >= {MIN_INGREDIENT_INDEX}', name="ck_ingredient_index_positive"
        ),
        CheckConstraint(
            f'"index" <= {MAX_INGREDIENT_INDEX}', name="ck_ingredient_index_max"
        ),
        CheckConstraint(
            f"amount > {INGREDIENT_AMOUNT_EXCLUSIVE_MIN}",
            name="ck_ingredient_amount_positive",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    index: Mapped[int] = mapped_column(nullable=False)
    amount: Mapped[Decimal] = mapped_column(
        Numeric(INGREDIENT_AMOUNT_PRECISION, INGREDIENT_AMOUNT_SCALE), nullable=False
    )
    foodstuff_id: Mapped[int] = mapped_column(
        ForeignKey("foodstuff.id", ondelete="RESTRICT"), nullable=False
    )
    recipe_version_id: Mapped[UUID] = mapped_column(
        ForeignKey("recipe_version.version_id", ondelete="CASCADE"), nullable=False
    )
    foodstuff: Mapped[Foodstuff] = relationship(back_populates="ingredients")
    recipe_version: Mapped[RecipeVersion] = relationship(back_populates="ingredients")


class Step(Base):
    __tablename__ = "step"
    __table_args__ = (
        CheckConstraint(
            min_trimmed_length_check("description", MIN_STEP_DESCRIPTION_LENGTH),
            name="ck_step_description_nonblank",
        ),
        UniqueConstraint("recipe_version_id", "index", name="uq_step_recipe_index"),
        CheckConstraint(f'"index" >= {MIN_STEP_INDEX}', name="ck_step_index_positive"),
        CheckConstraint(f'"index" <= {MAX_STEP_INDEX}', name="ck_step_index_max"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    index: Mapped[int] = mapped_column(nullable=False)
    description: Mapped[str] = mapped_column(
        String(MAX_STEP_DESCRIPTION_LENGTH), nullable=False
    )
    recipe_version_id: Mapped[UUID] = mapped_column(
        ForeignKey("recipe_version.version_id", ondelete="CASCADE"), nullable=False
    )
    recipe_version: Mapped[RecipeVersion] = relationship(back_populates="steps")
