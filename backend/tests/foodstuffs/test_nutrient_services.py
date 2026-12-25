from collections.abc import Callable
from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import select

from app.core.exceptions import ForbiddenError
from app.foodstuffs.models.foodstuff import Foodstuff
from app.foodstuffs.models.foodstuff_nutrient import FoodstuffNutrient
from app.foodstuffs.models.unit import Unit
from app.foodstuffs.schemas.foodstuff import FoodstuffCreate, FoodstuffUpdate
from app.foodstuffs.schemas.nutrition_enrichment import (
    FoodstuffNutritionSnapshot,
    NutritionFill,
)
from app.foodstuffs.services.foodstuffs import (
    create_foodstuff,
    delete_foodstuff,
    fill_foodstuff_nutrition,
    update_foodstuff,
)
from app.identity.schemas.user import UserOut
from app.infrastructure.database.session import SessionLocal


def cited(key: str, value: str) -> FoodstuffNutrient:
    return FoodstuffNutrient(
        nutrient=key,
        value=Decimal(value),
        source_url=f"https://example.test/{key}",
        source_consulted_on=date(2024, 1, 1),
        source_category="manufacturer",
        is_estimate=False,
    )


def seed(owner_id: int) -> int:
    with SessionLocal.begin() as session:
        item = Foodstuff(
            name="Oats",
            unit=Unit.G,
            owner_id=owner_id,
            nutrients=[
                cited("kcal", "1"),
                cited("protein", "0"),
                cited("carbs", "2"),
                cited("fat", "3"),
            ],
        )
        session.add(item)
        session.flush()
        return item.id


def evidence(
    value: Decimal,
    url: str | None,
    consulted: date | None = None,
    category: str | None = None,
    estimate: bool | None = None,
) -> tuple[Decimal, str | None, date | None, str | None, bool | None]:
    if url is not None and consulted is None:
        return (value, url, date(2024, 1, 1), "manufacturer", False)
    return (value, url, consulted, category, estimate)


def rows(
    item_id: int,
) -> dict[str, tuple[Decimal, str | None, date | None, str | None, bool | None]]:
    with SessionLocal() as session:
        item = session.get(Foodstuff, item_id)
        assert item is not None
        return {
            row.nutrient: (
                row.value,
                row.source_url,
                row.source_consulted_on,
                row.source_category,
                row.is_estimate,
            )
            for row in item.nutrients
        }


def test_create_stores_only_known_values_uncited(
    provider_user: Callable[[str], UserOut],
) -> None:
    owner = provider_user("Owner")
    with SessionLocal.begin() as session:
        item = create_foodstuff(
            session,
            FoodstuffCreate(
                name="Oats",
                unit=Unit.G,
                kcal=Decimal("1.2345"),
                protein=Decimal(0),
                fat=None,
            ),
            owner_id=owner.id,
        )
        item_id = item.id
    assert rows(item_id) == {
        "kcal": evidence(Decimal("1.2345"), None),
        "protein": evidence(Decimal(0), None),
    }


def test_patch_preserves_equal_and_omitted_evidence_and_clears_changed(
    provider_user: Callable[[str], UserOut],
) -> None:
    owner = provider_user("Owner")
    item_id = seed(owner.id)
    with SessionLocal.begin() as session:
        item = session.get_one(Foodstuff, item_id)
        item.nutrients.append(cited("fiber", "4"))
    with SessionLocal.begin() as session:
        result = update_foodstuff(
            session,
            item_id,
            FoodstuffUpdate(
                kcal=Decimal("1.0000"),
                protein=Decimal("0.0000"),
                carbs=Decimal(5),
                fat=None,
            ),
            owner_id=owner.id,
        )
        assert (
            result.kcal,
            result.protein,
            result.carbs,
            result.fat,
            result.fiber,
        ) == (
            Decimal(1),
            Decimal(0),
            Decimal(5),
            None,
            Decimal(4),
        )
    assert rows(item_id) == {
        "kcal": evidence(Decimal(1), "https://example.test/kcal"),
        "protein": evidence(Decimal(0), "https://example.test/protein"),
        "carbs": evidence(Decimal(5), None),
        "fiber": evidence(Decimal(4), "https://example.test/fiber"),
    }


def test_patch_flush_rolls_back_values_and_citations(
    provider_user: Callable[[str], UserOut],
) -> None:
    owner = provider_user("Owner")
    item_id = seed(owner.id)
    before = rows(item_id)
    with pytest.raises(RuntimeError), SessionLocal.begin() as session:
        update_foodstuff(
            session,
            item_id,
            FoodstuffUpdate(kcal=Decimal(7), protein=None),
            owner_id=owner.id,
        )
        session.flush()
        raise RuntimeError("rollback")
    assert rows(item_id) == before


@pytest.mark.parametrize("unit", [Unit.G, Unit.ML, Unit.PIECE])
def test_metadata_patch_preserves_evidence(
    provider_user: Callable[[str], UserOut], unit: Unit
) -> None:
    owner = provider_user("Owner")
    item_id = seed(owner.id)
    before = rows(item_id)
    with SessionLocal.begin() as session:
        update_foodstuff(
            session,
            item_id,
            FoodstuffUpdate(
                name="Changed", brand="Brand", details="Details", unit=unit
            ),
            owner_id=owner.id,
        )
    assert rows(item_id) == before


def test_fill_refreshes_preloaded_rows(provider_user: Callable[[str], UserOut]) -> None:
    owner = provider_user("Owner")
    item_id = seed(owner.id)
    with SessionLocal.begin() as first:
        stale = first.get(Foodstuff, item_id)
        assert stale is not None
        assert len(stale.nutrients) == 4
        with SessionLocal.begin() as second:
            item = second.get(Foodstuff, item_id)
            assert item is not None
            item.kcal = Decimal(7)
            row = next(row for row in item.nutrients if row.nutrient == "kcal")
            row.source_url = "https://example.test/new"
            row.source_consulted_on = date(2024, 2, 1)
            row.source_category = "retailer"
            row.is_estimate = True
            item.nutrients.append(cited("fiber", "9"))
        result = fill_foodstuff_nutrition(
            first,
            item_id,
            FoodstuffNutritionSnapshot(
                name="Oats", brand=None, details=None, unit=Unit.G
            ),
            NutritionFill(kcal=Decimal(8), fiber=Decimal(8)),
            owner_id=owner.id,
        )
        assert result.applied == []
        assert result.retained == ["kcal", "fiber"]
        assert result.foodstuff.kcal == Decimal(7)
        assert result.foodstuff.fiber == Decimal(9)
    assert rows(item_id)["fiber"] == evidence(Decimal(9), "https://example.test/fiber")
    assert rows(item_id)["kcal"] == evidence(
        Decimal(7), "https://example.test/new", date(2024, 2, 1), "retailer", True
    )


def test_patch_refreshes_preloaded_rows(
    provider_user: Callable[[str], UserOut],
) -> None:
    owner = provider_user("Owner")
    item_id = seed(owner.id)
    with SessionLocal.begin() as first:
        stale = first.get(Foodstuff, item_id)
        assert stale is not None
        assert stale.kcal == Decimal(1)
        with SessionLocal.begin() as second:
            item = second.get(Foodstuff, item_id)
            assert item is not None
            item.kcal = Decimal(7)
            row = next(row for row in item.nutrients if row.nutrient == "kcal")
            row.source_url = "https://example.test/new"
            row.source_consulted_on = date(2024, 2, 1)
            row.source_category = "retailer"
            row.is_estimate = True
        result = update_foodstuff(
            first, item_id, FoodstuffUpdate(kcal=Decimal(7)), owner_id=owner.id
        )
        assert result.kcal == Decimal(7)
    assert rows(item_id)["kcal"] == evidence(
        Decimal(7), "https://example.test/new", date(2024, 2, 1), "retailer", True
    )
    assert rows(item_id)["protein"] == evidence(
        Decimal(0), "https://example.test/protein"
    )


@pytest.fixture
def other_user_foodstuff(provider_user: Callable[[str], UserOut]) -> tuple[int, int]:
    owner = provider_user("Owner")
    other = provider_user("Other")
    return seed(owner.id), other.id


def test_non_owner_cannot_update_foodstuff(
    other_user_foodstuff: tuple[int, int],
) -> None:
    item_id, other_id = other_user_foodstuff
    before = rows(item_id)
    with pytest.raises(ForbiddenError), SessionLocal.begin() as session:
        update_foodstuff(
            session, item_id, FoodstuffUpdate(kcal=Decimal(8)), owner_id=other_id
        )
    assert rows(item_id) == before


def test_non_owner_cannot_delete_foodstuff(
    other_user_foodstuff: tuple[int, int],
) -> None:
    item_id, other_id = other_user_foodstuff
    before = rows(item_id)
    with pytest.raises(ForbiddenError), SessionLocal.begin() as session:
        delete_foodstuff(session, item_id, owner_id=other_id)
    assert rows(item_id) == before


def test_delete_cascades_nutrients_without_affecting_sibling(
    provider_user: Callable[[str], UserOut],
) -> None:
    owner = provider_user("Owner")
    item_id = seed(owner.id)
    with SessionLocal.begin() as session:
        target = session.get_one(Foodstuff, item_id)
        target.nutrients.append(FoodstuffNutrient(nutrient="fiber", value=Decimal(4)))
        sibling = Foodstuff(
            name="Sibling",
            unit=Unit.G,
            owner_id=owner.id,
            nutrients=[
                cited("kcal", "2"),
                FoodstuffNutrient(nutrient="fiber", value=Decimal(3)),
            ],
        )
        session.add(sibling)
        session.flush()
        sibling_id = sibling.id
    sibling_before = rows(sibling_id)
    with SessionLocal.begin() as session:
        delete_foodstuff(session, item_id, owner_id=owner.id)
    with SessionLocal() as session:
        assert session.get(Foodstuff, item_id) is None
        assert rows(sibling_id) == sibling_before
        assert (
            session.scalars(
                select(FoodstuffNutrient).where(
                    FoodstuffNutrient.foodstuff_id == item_id
                )
            ).all()
            == []
        )


def test_fill_retains_cited_zero_and_known_value(
    provider_user: Callable[[str], UserOut],
) -> None:
    owner = provider_user("Owner")
    item_id = seed(owner.id)
    with SessionLocal.begin() as session:
        item = session.get_one(Foodstuff, item_id)
        item.fat = None
    with SessionLocal.begin() as session:
        result = fill_foodstuff_nutrition(
            session,
            item_id,
            FoodstuffNutritionSnapshot(
                name="Oats", brand=None, details=None, unit=Unit.G
            ),
            NutritionFill(kcal=Decimal(8), protein=Decimal(4), fiber=Decimal(5)),
            owner_id=owner.id,
        )
        assert result.applied == ["fiber"]
        assert result.retained == ["kcal", "protein"]
        assert (
            result.foodstuff.kcal,
            result.foodstuff.protein,
            result.foodstuff.fiber,
        ) == (Decimal(1), Decimal(0), Decimal(5))
    stored = rows(item_id)
    assert "fat" not in stored
    assert stored["fiber"] == evidence(Decimal(5), None)
    assert stored["kcal"] == evidence(Decimal(1), "https://example.test/kcal")
    assert stored["protein"] == evidence(Decimal(0), "https://example.test/protein")


def test_non_owner_fill_keeps_evidence(provider_user: Callable[[str], UserOut]) -> None:
    owner = provider_user("Owner")
    other = provider_user("Other")
    item_id = seed(owner.id)
    before = rows(item_id)
    with pytest.raises(ForbiddenError), SessionLocal.begin() as session:
        fill_foodstuff_nutrition(
            session,
            item_id,
            FoodstuffNutritionSnapshot(
                name="Oats", brand=None, details=None, unit=Unit.G
            ),
            NutritionFill(fiber=Decimal(5)),
            owner_id=other.id,
        )
    assert rows(item_id) == before


def test_concurrent_fills_serialize_on_parent_lock(
    provider_user: Callable[[str], UserOut],
) -> None:
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event
    from time import monotonic, sleep

    from sqlalchemy import text

    owner = provider_user("Owner")
    item_id = seed(owner.id)
    expected = FoodstuffNutritionSnapshot(
        name="Oats", brand=None, details=None, unit=Unit.G
    )
    started = Event()
    second_pid: list[int] = []

    def fill_second() -> tuple[list[str], list[str], Decimal | None]:
        with SessionLocal.begin() as session:
            pid = session.scalar(text("SELECT pg_backend_pid()"))
            assert pid is not None
            second_pid.append(pid)
            started.set()
            result = fill_foodstuff_nutrition(
                session,
                item_id,
                expected,
                NutritionFill(fiber=Decimal(8)),
                owner_id=owner.id,
            )
            return result.applied, result.retained, result.foodstuff.fiber

    with ThreadPoolExecutor(max_workers=1) as executor:
        with SessionLocal.begin() as first:
            winner = fill_foodstuff_nutrition(
                first,
                item_id,
                expected,
                NutritionFill(fiber=Decimal(7)),
                owner_id=owner.id,
            )
            assert winner.applied == ["fiber"]
            future = executor.submit(fill_second)
            assert started.wait(5)
            deadline = monotonic() + 5
            with SessionLocal() as observer:
                while monotonic() < deadline:
                    waiting = observer.scalar(
                        text(
                            "SELECT wait_event_type = 'Lock' FROM pg_stat_activity WHERE pid = :pid"
                        ),
                        {"pid": second_pid[0]},
                    )
                    if waiting:
                        break
                    sleep(0.05)
                assert waiting, "second transaction did not reach a database lock wait"
        assert future.result(timeout=5) == ([], ["fiber"], Decimal(7))
    assert rows(item_id)["fiber"] == evidence(Decimal(7), None)


def test_catalogue_batches_nutrient_reads(
    provider_user: Callable[[str], UserOut],
) -> None:
    from sqlalchemy import event

    from app.foodstuffs.services.foodstuffs import (
        list_foodstuffs,
    )
    from app.infrastructure.database.session import engine

    owner = provider_user("Owner")
    single_owner = provider_user("Single owner")
    with SessionLocal.begin() as session:
        session.add(
            Foodstuff(
                name="Single", unit=Unit.G, owner_id=single_owner.id, kcal=Decimal(0)
            )
        )
        items = [
            Foodstuff(
                name=f"Food {index}",
                unit=Unit.G,
                owner_id=owner.id,
                kcal=Decimal(index),
            )
            for index in range(5)
        ]
        session.add_all(items)
        session.flush()
    statements: list[str] = []

    def record(
        conn: object,
        cursor: object,
        statement: str,
        parameters: object,
        context: object,
        executemany: bool,
    ) -> None:
        if (
            statement.lstrip().upper().startswith("SELECT")
            and "foodstuff_nutrient" in statement.lower()
        ):
            statements.append(statement)

    event.listen(engine, "before_cursor_execute", record)
    try:
        with SessionLocal() as session:
            single = list_foodstuffs(session, owner_id=single_owner.id)
            assert len(single) == 1
            assert single[0].kcal == Decimal(0)
            assert single[0].fiber is None
        assert 0 < len(statements) <= 1
        statements.clear()
        with SessionLocal() as session:
            catalogue = list_foodstuffs(session, owner_id=owner.id)
            assert len(catalogue) == 5
            assert [item.kcal for item in catalogue] == [
                Decimal(index) for index in range(5)
            ]
        assert len(statements) <= 1
    finally:
        event.remove(engine, "before_cursor_execute", record)


def test_bulk_resolution_batches_nutrient_reads(
    provider_user: Callable[[str], UserOut],
) -> None:
    from sqlalchemy import event

    from app.foodstuffs.services.foodstuffs import (
        owned_foodstuffs_by_id,
    )
    from app.infrastructure.database.session import engine

    owner = provider_user("Owner")
    with SessionLocal.begin() as session:
        items = [
            Foodstuff(
                name=f"Food {index}",
                unit=Unit.G,
                owner_id=owner.id,
                kcal=Decimal(index),
            )
            for index in range(5)
        ]
        session.add_all(items)
        session.flush()
        ids = [item.id for item in items]
    statements: list[str] = []

    def record(
        conn: object,
        cursor: object,
        statement: str,
        parameters: object,
        context: object,
        executemany: bool,
    ) -> None:
        if (
            statement.lstrip().upper().startswith("SELECT")
            and "foodstuff_nutrient" in statement.lower()
        ):
            statements.append(statement)

    event.listen(engine, "before_cursor_execute", record)
    try:
        with SessionLocal() as session:
            selected = owned_foodstuffs_by_id(session, ids, owner_id=owner.id)
            assert len(selected) == 5
            assert [selected[item_id].kcal for item_id in ids] == [
                Decimal(index) for index in range(5)
            ]
        assert len(statements) <= 1
    finally:
        event.remove(engine, "before_cursor_execute", record)


def test_recipe_usage_guard_preserves_cited_rows(
    client: object, signed_in_user: UserOut
) -> None:
    from fastapi.testclient import TestClient

    from app.core.exceptions import ConflictError
    from tests.foodstuffs.helpers import create_foodstuff
    from tests.recipes.helpers import create_recipe

    assert isinstance(client, TestClient)
    food = create_foodstuff(client)
    item_id = food["id"]
    with SessionLocal.begin() as session:
        item = session.get(Foodstuff, item_id)
        assert item is not None
        row = next(row for row in item.nutrients if row.nutrient == "kcal")
        row.source_url = "https://example.test/label"
        row.source_consulted_on = date(2024, 1, 1)
        row.source_category = "manufacturer"
        row.is_estimate = False
    create_recipe(client, "Recipe", item_id)
    before = rows(item_id)
    with pytest.raises(ConflictError), SessionLocal.begin() as session:
        delete_foodstuff(session, item_id, owner_id=signed_in_user.id)
    assert rows(item_id) == before


@pytest.mark.parametrize(
    ("field", "value"),
    [("name", "Other"), ("brand", "Brand"), ("details", "Details"), ("unit", Unit.ML)],
)
def test_stale_fill_snapshot_preserves_citations(
    provider_user: Callable[[str], UserOut], field: str, value: str | Unit
) -> None:
    from app.core.exceptions import ConflictError

    owner = provider_user("Owner")
    item_id = seed(owner.id)
    before = rows(item_id)
    expected = FoodstuffNutritionSnapshot(
        name="Oats", brand=None, details=None, unit=Unit.G
    ).model_copy(update={field: value})
    with pytest.raises(ConflictError), SessionLocal.begin() as session:
        fill_foodstuff_nutrition(
            session,
            item_id,
            expected,
            NutritionFill(fiber=Decimal(5)),
            owner_id=owner.id,
        )
    assert rows(item_id) == before


def test_unit_and_nutrition_change_follow_normal_evidence_rules(
    provider_user: Callable[[str], UserOut],
) -> None:
    owner = provider_user("Owner")
    item_id = seed(owner.id)
    with SessionLocal.begin() as session:
        item = update_foodstuff(
            session,
            item_id,
            FoodstuffUpdate(unit=Unit.PIECE, kcal=Decimal(9), protein=None),
            owner_id=owner.id,
        )
        assert item.unit == Unit.PIECE
    assert rows(item_id) == {
        "kcal": evidence(Decimal(9), None),
        "carbs": evidence(Decimal(2), "https://example.test/carbs"),
        "fat": evidence(Decimal(3), "https://example.test/fat"),
    }
