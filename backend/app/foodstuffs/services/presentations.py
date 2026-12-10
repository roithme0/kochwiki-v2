from app.foodstuffs.models.foodstuff import Foodstuff
from app.foodstuffs.schemas.foodstuff import (
    FoodstuffDetailOut,
    FoodstuffOut,
    FoodstuffSummaryOut,
)


def foodstuff_summary_out(foodstuff: Foodstuff) -> FoodstuffSummaryOut:
    return FoodstuffSummaryOut(
        id=foodstuff.id,
        imageId=foodstuff.image_id,
        name=foodstuff.name,
        brand=foodstuff.brand,
        details=foodstuff.details,
        unit=foodstuff.unit,
        category=foodstuff.category,
        unitVerbose=foodstuff.unit.verbose_name,
        kcal=foodstuff.kcal,
        carbs=foodstuff.carbs,
        protein=foodstuff.protein,
        fat=foodstuff.fat,
        fiber=foodstuff.fiber,
    )


def foodstuff_out(foodstuff: Foodstuff) -> FoodstuffOut:
    summary = foodstuff_summary_out(foodstuff)
    return FoodstuffOut(
        id=summary.id,
        imageId=summary.imageId,
        name=summary.name,
        brand=summary.brand,
        details=summary.details,
        unit=summary.unit,
        category=summary.category,
        unitVerbose=summary.unitVerbose,
        kcal=summary.kcal,
        carbs=summary.carbs,
        protein=summary.protein,
        fat=summary.fat,
        fiber=summary.fiber,
        recipeVersionIds=sorted(
            {ingredient.recipe_version_id for ingredient in foodstuff.ingredients}
        ),
    )


def foodstuff_detail_out(foodstuff: Foodstuff, *, user_id: int) -> FoodstuffDetailOut:
    return FoodstuffDetailOut(
        **foodstuff_out(foodstuff).model_dump(),
        isOwner=foodstuff.owner_id == user_id,
    )
