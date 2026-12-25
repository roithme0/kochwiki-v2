from decimal import Decimal

from tests.nutrient_assertions import assert_no_citations


def assert_numeric_contract(
    body: dict, *, fiber: int | None = None, carbs: int | None = 60, fat: int | None = 7
) -> None:
    assert {"kcal", "carbs", "protein", "fat", "fiber"} <= body.keys()
    assert Decimal(str(body["kcal"])) == Decimal("1.2345")
    assert type(body["kcal"]) in (int, float)
    assert body["protein"] == 0 and type(body["protein"]) in (int, float)
    assert body["fiber"] == fiber
    if fiber is not None:
        assert type(body["fiber"]) in (int, float)
    for key, expected in (("carbs", carbs), ("fat", fat)):
        assert body[key] == expected
        if expected is not None:
            assert type(body[key]) in (int, float)
    assert_no_citations(body)
