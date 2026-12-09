import pytest
from pydantic import ValidationError

from app.recipes.schemas.proposal import ProposalRecipe
from app.recipes.schemas.recipe import (
    RecipePresentationResolve,
    RecipeVersionWrite,
    StepWrite,
)


def test_recipe_required_text_is_trimmed_before_validation() -> None:
    recipe = RecipeVersionWrite.model_validate(
        {
            "name": "\u2003 Soup\t",
            "servings": 1,
            "steps": [{"index": 1, "description": "\n Stir \u2003"}],
        }
    )
    assert recipe.name == "Soup"
    assert recipe.steps[0].description == "Stir"


@pytest.mark.parametrize("value", ["", " \t\n", "\u2003\u00a0"])
def test_recipe_required_text_rejects_blank_values(value: str) -> None:
    with pytest.raises(ValidationError):
        RecipeVersionWrite.model_validate({"name": value, "servings": 1})
    with pytest.raises(ValidationError):
        StepWrite.model_validate({"index": 1, "description": value})


@pytest.mark.parametrize("schema", [RecipeVersionWrite, ProposalRecipe])
@pytest.mark.parametrize("field", ["name", "description"])
def test_recipe_input_rejects_nul_characters(
    schema: type[RecipeVersionWrite] | type[ProposalRecipe], field: str
) -> None:
    payload = {
        "name": "Soup\x00" if field == "name" else "Soup",
        "servings": 1,
        "ingredients": [],
        "steps": [
            {
                "index": 1,
                "description": "Stir\x00" if field == "description" else "Stir",
            }
        ],
    }
    with pytest.raises(ValidationError, match="NUL"):
        schema.model_validate(payload)


def test_presentation_resolve_rejects_nul_in_step() -> None:
    with pytest.raises(ValidationError, match="NUL"):
        RecipePresentationResolve.model_validate(
            {
                "servings": 1,
                "preptime": None,
                "ingredients": [],
                "steps": [{"index": 1, "description": "Stir\x00"}],
            }
        )
