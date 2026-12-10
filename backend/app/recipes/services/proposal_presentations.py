from collections.abc import Mapping
from uuid import UUID

from sqlalchemy.orm import Session

from app.foodstuffs.models.foodstuff import Foodstuff
from app.foodstuffs.services.foodstuffs import owned_foodstuffs_by_id
from app.foodstuffs.services.presentations import foodstuff_summary_out
from app.recipes.schemas.proposal import (
    ExistingProposalFoodstuff,
    ProposalFoodstuff,
    ProposalPresentationIngredientOut,
    RecipeProposalPresentationOut,
    ResolvedExistingProposalFoodstuff,
    ResolvedTemporaryProposalFoodstuff,
)
from app.recipes.schemas.recipe import RecipePresentationStepOut
from app.recipes.services.nutrition import (
    ResolvedNutritionIngredient,
    nutrition_per_serving,
)
from app.recipes.services.nutrition_presentations import nutrition_fields
from app.recipes.services.proposal_store import RecipeProposalStore


def resolve_recipe_proposal_presentation(
    session: Session, store: RecipeProposalStore, proposal_id: UUID, *, user_id: int
) -> RecipeProposalPresentationOut:
    recipe = store.get(proposal_id, user_id=user_id).recipe
    foodstuff_ids = {
        ingredient.foodstuff.foodstuffId
        for ingredient in recipe.ingredients
        if isinstance(ingredient.foodstuff, ExistingProposalFoodstuff)
    }
    with session.no_autoflush:
        foodstuffs = owned_foodstuffs_by_id(session, foodstuff_ids, owner_id=user_id)

        ingredients: list[ProposalPresentationIngredientOut] = []
        nutrition_ingredients: list[ResolvedNutritionIngredient] = []
        for ingredient in sorted(recipe.ingredients, key=lambda item: item.index):
            resolved = _resolve_proposal_foodstuff(ingredient.foodstuff, foodstuffs)
            ingredients.append(
                ProposalPresentationIngredientOut(
                    index=ingredient.index, amount=ingredient.amount, foodstuff=resolved
                )
            )
            nutrition_ingredients.append(
                ResolvedNutritionIngredient(ingredient.amount, resolved)
            )

    nutrition = nutrition_per_serving(nutrition_ingredients, recipe.servings)
    return RecipeProposalPresentationOut(
        name=recipe.name,
        servings=recipe.servings,
        preptime=recipe.preptime,
        **nutrition_fields(nutrition),
        ingredients=ingredients,
        steps=[
            RecipePresentationStepOut(index=step.index, description=step.description)
            for step in sorted(recipe.steps, key=lambda item: item.index)
        ],
    )


def _resolve_proposal_foodstuff(
    foodstuff: ProposalFoodstuff, foodstuffs: Mapping[int, Foodstuff]
) -> ResolvedExistingProposalFoodstuff | ResolvedTemporaryProposalFoodstuff:
    if isinstance(foodstuff, ExistingProposalFoodstuff):
        summary = foodstuff_summary_out(foodstuffs[foodstuff.foodstuffId])
        return ResolvedExistingProposalFoodstuff.model_validate(
            {
                **summary.model_dump(),
                "kind": "existing",
            }
        )
    definition = foodstuff.definition
    return ResolvedTemporaryProposalFoodstuff.model_validate(
        {
            **definition.model_dump(),
            "kind": "temporary",
            "imageId": None,
            "unitVerbose": definition.unit.verbose_name,
        }
    )
