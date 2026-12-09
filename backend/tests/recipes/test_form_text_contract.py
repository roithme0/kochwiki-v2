import json
from pathlib import Path
from typing import TypedDict

import pytest
from pydantic import BaseModel, ValidationError

from app.foodstuffs.config import BRAND_MAX_LENGTH, DETAILS_MAX_LENGTH, NAME_MAX_LENGTH
from app.foodstuffs.schemas.foodstuff import FoodstuffCreate, FoodstuffUpdate
from app.recipes.config import MAX_NAME_LENGTH, MAX_STEP_DESCRIPTION_LENGTH
from app.recipes.schemas.recipe import RecipeVersionWrite, StepWrite


class Case(TypedDict):
    name: str
    input: str
    required: str | None
    optional: str | None


CASES: list[Case] = json.loads(
    (
        Path(__file__).resolve().parents[3]
        / "test-fixtures/form-text-normalization.json"
    ).read_text(encoding="utf-8-sig")
)
FIELDS: list[tuple[type[BaseModel], str, int, bool]] = [
    (FoodstuffCreate, "name", NAME_MAX_LENGTH, True),
    (FoodstuffUpdate, "name", NAME_MAX_LENGTH, True),
    (FoodstuffCreate, "brand", BRAND_MAX_LENGTH, False),
    (FoodstuffUpdate, "brand", BRAND_MAX_LENGTH, False),
    (FoodstuffCreate, "details", DETAILS_MAX_LENGTH, False),
    (FoodstuffUpdate, "details", DETAILS_MAX_LENGTH, False),
    (RecipeVersionWrite, "name", MAX_NAME_LENGTH, True),
    (StepWrite, "description", MAX_STEP_DESCRIPTION_LENGTH, True),
]


def payload(schema: type[BaseModel], field: str, value: str) -> dict[str, object]:
    base: dict[str, object] = (
        {"name": "Soup", "unit": "G"}
        if schema in (FoodstuffCreate, FoodstuffUpdate)
        else (
            {"name": "Soup", "servings": 1}
            if schema is RecipeVersionWrite
            else {"index": 1}
        )
    )
    base[field] = value
    return base


@pytest.mark.parametrize("schema,field,maximum,required", FIELDS)
@pytest.mark.parametrize(
    "case", [pytest.param(case, id=case["name"]) for case in CASES]
)
def test_shared_text_normalization(
    schema: type[BaseModel], field: str, maximum: int, required: bool, case: Case
) -> None:
    expected = case["required" if required else "optional"]
    if "\0" in case["input"] or (required and expected is None):
        with pytest.raises(ValidationError):
            schema.model_validate(payload(schema, field, case["input"]))
    else:
        result = schema.model_validate(payload(schema, field, case["input"]))
        assert getattr(result, field) == expected


@pytest.mark.parametrize("schema,field,maximum,required", FIELDS)
def test_unicode_text_boundaries(
    schema: type[BaseModel], field: str, maximum: int, required: bool
) -> None:
    assert (
        getattr(schema.model_validate(payload(schema, field, " \u0085x ")), field)
        == "x"
    )
    value = "x" * (maximum - 1) + "🍎"
    assert (
        getattr(
            schema.model_validate(payload(schema, field, f" \u0085{value} ")), field
        )
        == value
    )
    with pytest.raises(ValidationError):
        schema.model_validate(payload(schema, field, value + "x"))
