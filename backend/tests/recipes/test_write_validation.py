import pytest
from pydantic import ValidationError

from app.recipes.schemas.recipe import RecipeVersionWrite


@pytest.mark.parametrize("collection", ["ingredients", "steps"])
def test_duplicate_write_indexes_are_rejected(collection: str) -> None:
    rows = (
        [
            {"index": 1, "foodstuffId": 1, "amount": 1},
            {"index": 1, "foodstuffId": 2, "amount": 1},
        ]
        if collection == "ingredients"
        else [
            {"index": 1, "description": "First"},
            {"index": 1, "description": "Second"},
        ]
    )
    with pytest.raises(ValidationError, match="indexes must be unique"):
        RecipeVersionWrite.model_validate(
            {"name": "Soup", "servings": 1, collection: rows}
        )
