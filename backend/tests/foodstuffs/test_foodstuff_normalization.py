from collections.abc import Callable
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import ModuleType

import pytest
from pydantic import ValidationError
from sqlalchemy import text

from app.foodstuffs.models.foodstuff import Foodstuff
from app.foodstuffs.models.unit import Unit
from app.foodstuffs.schemas.foodstuff import FoodstuffCreate, FoodstuffUpdate
from app.foodstuffs.schemas.nutrition_enrichment import FoodstuffNutritionSnapshot
from app.identity.schemas.user import UserOut
from app.infrastructure.database.session import engine
from app.recipes.schemas.proposal import TemporaryProposalFoodstuff


def load_migration() -> ModuleType:
    path = (
        Path(__file__).resolve().parents[2]
        / "alembic/versions/20261205_27_normalize_foodstuff_text.py"
    )
    spec = spec_from_file_location("foodstuff_normalization_migration", path)
    assert spec is not None and spec.loader is not None
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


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


def test_enrichment_identity_preserves_exact_snapshot() -> None:
    snapshot = FoodstuffNutritionSnapshot(
        name=" Oats ", brand=" ", details=" raw ", unit=Unit.G
    )
    assert (snapshot.name, snapshot.brand, snapshot.details) == (" Oats ", " ", " raw ")


def test_migration_normalizes_existing_text_across_owners(
    provider_user: Callable[[str], UserOut], monkeypatch: pytest.MonkeyPatch
) -> None:
    owner = provider_user("owner")
    other_owner = provider_user("other")
    migration = load_migration()
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO foodstuff (owner_id, name, brand, details, unit) VALUES (:owner, :name, :brand, :details, 'G')"
            ),
            [
                {
                    "owner": owner.id,
                    "name": "\u2003Oats\t",
                    "brand": "\t",
                    "details": " raw\n",
                },
                {
                    "owner": other_owner.id,
                    "name": "Oats",
                    "brand": None,
                    "details": "\u2003",
                },
            ],
        )
        monkeypatch.setattr(migration.op, "get_bind", lambda: connection)
        migration.upgrade()
        rows = connection.execute(
            text(
                "SELECT owner_id, name, brand, details FROM foodstuff ORDER BY owner_id"
            )
        ).all()
        assert [(row.name, row.brand, row.details) for row in rows] == [
            ("Oats", None, "raw"),
            ("Oats", None, None),
        ]


@pytest.mark.parametrize(
    "invalid_name, invalid_brand, error",
    [(" Oats ", " ", "duplicates"), ("\t\u2003", "Other", "blank name")],
)
def test_migration_stops_before_changing_existing_data(
    provider_user: Callable[[str], UserOut],
    monkeypatch: pytest.MonkeyPatch,
    invalid_name: str,
    invalid_brand: str,
    error: str,
) -> None:
    owner = provider_user("owner")
    migration = load_migration()
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO foodstuff (owner_id, name, brand, unit) VALUES (:owner, :name, :brand, 'G')"
            ),
            [
                {"owner": owner.id, "name": "Oats", "brand": None},
                {"owner": owner.id, "name": invalid_name, "brand": invalid_brand},
            ],
        )
        monkeypatch.setattr(migration.op, "get_bind", lambda: connection)
        with pytest.raises(RuntimeError, match=error):
            migration.upgrade()
        rows = connection.execute(
            text("SELECT name, brand FROM foodstuff ORDER BY id")
        ).all()
        assert [(row.name, row.brand) for row in rows] == [
            ("Oats", None),
            (invalid_name, invalid_brand),
        ]
