import pytest
from pydantic import ValidationError

from app.foodstuffs.models.foodstuff import Foodstuff
from app.foodstuffs.models.unit import Unit
from app.foodstuffs.schemas.foodstuff import FoodstuffCreate, FoodstuffUpdate
from app.recipes.schemas.proposal import TemporaryProposalFoodstuff


@pytest.mark.parametrize("schema", [FoodstuffCreate, FoodstuffUpdate])
def test_input_normalizes_text_before_validation(
    schema: type[FoodstuffCreate] | type[FoodstuffUpdate],
) -> None:
    result = schema.model_validate(
        {"name": "\u2003Oats\t", "brand": "\n Mill ", "details": "\t ", "unit": "G"}
    )
    assert (result.name, result.brand, result.details) == ("Oats", "Mill", None)


@pytest.mark.parametrize("schema", [FoodstuffCreate, FoodstuffUpdate])
def test_input_rejects_blank_normalized_name(
    schema: type[FoodstuffCreate] | type[FoodstuffUpdate],
) -> None:
    with pytest.raises(ValidationError):
        schema.model_validate({"name": "\t\u2003", "unit": "G"})


def test_orm_assignments_normalize_text_and_reject_blank_names() -> None:
    foodstuff = Foodstuff(name=" Oats ", brand="\t", details=" peeled ", unit=Unit.G)
    assert (foodstuff.name, foodstuff.brand, foodstuff.details) == (
        "Oats",
        None,
        "peeled",
    )
    foodstuff.brand = " Mill "
    foodstuff.details = "\u2003"
    assert (foodstuff.brand, foodstuff.details) == ("Mill", None)
    with pytest.raises(ValueError):
        foodstuff.name = " \t"


def test_temporary_proposal_normalizes_foodstuff() -> None:
    proposal = TemporaryProposalFoodstuff.model_validate(
        {
            "kind": "temporary",
            "definition": {
                "name": " Oats ",
                "brand": " \t",
                "details": " raw ",
                "unit": "G",
            },
        }
    )
    assert (
        proposal.definition.name,
        proposal.definition.brand,
        proposal.definition.details,
    ) == ("Oats", None, "raw")


@pytest.mark.parametrize("schema", [FoodstuffCreate, FoodstuffUpdate])
@pytest.mark.parametrize("field", ["name", "brand", "details"])
def test_foodstuff_input_rejects_nul_characters(
    schema: type[FoodstuffCreate] | type[FoodstuffUpdate], field: str
) -> None:
    payload = {"name": "Oats", "unit": "G", field: "text\x00value"}
    with pytest.raises(ValidationError, match="NUL"):
        schema.model_validate(payload)


def test_temporary_proposal_rejects_nul_in_foodstuff() -> None:
    with pytest.raises(ValidationError, match="NUL"):
        TemporaryProposalFoodstuff.model_validate(
            {
                "kind": "temporary",
                "definition": {"name": "Oats", "brand": "\x00", "unit": "G"},
            }
        )
