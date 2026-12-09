from decimal import Decimal
from http import HTTPStatus
from typing import TypedDict, cast

import pytest
from fastapi.testclient import TestClient

from app.foodstuffs.config import NUTRITION_PRECISION, NUTRITION_SCALE
from app.images.config import IMAGE_UPLOAD_POLICY
from app.recipes.config import (
    INGREDIENT_AMOUNT_EXCLUSIVE_MIN,
    INGREDIENT_AMOUNT_SCALE,
    MAX_INGREDIENT_AMOUNT,
    MAX_INGREDIENT_INDEX,
    MAX_STEP_INDEX,
    MIN_INGREDIENT_INDEX,
    MIN_STEP_INDEX,
)


class Schema(TypedDict, total=False):
    properties: dict[str, "Schema"]
    anyOf: list["Schema"]
    type: str
    minimum: float
    maximum: float
    exclusiveMinimum: float
    multipleOf: float
    maxItems: int


class Components(TypedDict):
    schemas: dict[str, Schema]


class Operation(TypedDict):
    post: dict[str, dict[str, str | int]]


class Contract(TypedDict):
    components: Components
    paths: dict[str, Operation]


@pytest.fixture
def contract(client: TestClient) -> Contract:
    response = client.get("/api/openapi.json")
    assert response.status_code == HTTPStatus.OK
    return cast(Contract, response.json())


def test_write_collection_limits(contract: Contract) -> None:
    schemas = contract["components"]["schemas"]
    properties = schemas["RecipeVersionWrite"]["properties"]
    assert (
        properties["ingredients"]["maxItems"]
        == MAX_INGREDIENT_INDEX - MIN_INGREDIENT_INDEX + 1
    )
    assert properties["steps"]["maxItems"] == MAX_STEP_INDEX - MIN_STEP_INDEX + 1


@pytest.mark.parametrize("schema", ["FoodstuffCreate", "FoodstuffUpdate"])
@pytest.mark.parametrize("field", ["kcal", "carbs", "protein", "fat", "fiber"])
def test_nutrition_write_schema(contract: Contract, schema: str, field: str) -> None:
    branches = contract["components"]["schemas"][schema]["properties"][field]["anyOf"]
    assert_nutrient_input_branches(branches, nullable=True)


def assert_nutrient_input_branches(branches: list[Schema], *, nullable: bool) -> None:
    number = next(branch for branch in branches if branch.get("type") == "number")
    quantum = Decimal(1).scaleb(-NUTRITION_SCALE)
    assert number["minimum"] == 0
    assert (
        Decimal(str(number["maximum"]))
        == Decimal(10) ** (NUTRITION_PRECISION - NUTRITION_SCALE) - quantum
    )
    assert Decimal(str(number["multipleOf"])) == quantum
    expected_types = {"number", "string", "null"} if nullable else {"number", "string"}
    assert {branch["type"] for branch in branches} == expected_types


def test_amount_and_upload_schema(contract: Contract) -> None:
    amount = contract["components"]["schemas"]["IngredientWrite"]["properties"][
        "amount"
    ]
    assert amount["exclusiveMinimum"] == INGREDIENT_AMOUNT_EXCLUSIVE_MIN
    assert Decimal(str(amount["maximum"])) == MAX_INGREDIENT_AMOUNT
    assert Decimal(str(amount["multipleOf"])) == Decimal(1).scaleb(
        -INGREDIENT_AMOUNT_SCALE
    )
    for path in ("/recipe-image-uploads", "/foodstuff-image-uploads"):
        assert (
            contract["paths"][path]["post"]["x-image-upload-policy"]
            == IMAGE_UPLOAD_POLICY
        )


@pytest.mark.parametrize("field", ["kcal", "carbs", "protein", "fat", "fiber"])
def test_shared_nutrient_inputs_and_output_schema(
    contract: Contract, field: str
) -> None:
    from app.foodstuffs.schemas.nutrition_enrichment import NutritionFill
    from app.recipes.schemas.proposal import TemporaryProposalFoodstuff

    output = contract["components"]["schemas"]["FoodstuffOut"]["properties"][field][
        "anyOf"
    ]
    fill = cast(Schema, NutritionFill.model_json_schema())["properties"][field]["anyOf"]
    temporary_schema = TemporaryProposalFoodstuff.model_json_schema()
    temporary = cast(Schema, temporary_schema["$defs"]["FoodstuffFields"])[
        "properties"
    ][field]["anyOf"]
    assert_nutrient_input_branches(fill, nullable=False)
    assert_nutrient_input_branches(temporary, nullable=True)
    number = next(branch for branch in output if branch.get("type") == "number")
    assert number["minimum"] == 0
    assert "maximum" not in number
    assert "multipleOf" not in number
    assert {branch["type"] for branch in output} == {"number", "null"}
