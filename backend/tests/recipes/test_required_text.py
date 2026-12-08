import pytest
from pydantic import ValidationError

from app.recipes.schemas.recipe import RecipeVersionWrite, StepWrite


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
