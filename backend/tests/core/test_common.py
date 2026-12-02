from decimal import Decimal

import pytest

from app.core.schemas.common import serialize_decimal, validate_numeric_decimal


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (1, Decimal(1)),
        (1.5, Decimal("1.5")),
        (Decimal("2.5"), Decimal("2.5")),
    ],
)
def test_validate_numeric_decimal_accepts_numbers(
    value: object, expected: Decimal
) -> None:
    result = validate_numeric_decimal(value)

    assert isinstance(result, Decimal)
    assert result == expected


@pytest.mark.parametrize(
    "value", ["12.5", True, False, None, [], set(), {}, float("inf")]
)
def test_validate_numeric_decimal_rejects_invalid_values(value: object) -> None:
    with pytest.raises(ValueError):
        validate_numeric_decimal(value)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (Decimal("-1.5"), -1.5),
        (Decimal(0), 0.0),
        (Decimal("1.5"), 1.5),
    ],
)
def test_serialize_decimal_returns_float(value: Decimal, expected: float) -> None:
    result = serialize_decimal(value)

    assert isinstance(result, float)
    assert result == expected


@pytest.mark.parametrize(
    "value",
    [Decimal("Infinity"), Decimal("NaN"), Decimal("1e1000"), Decimal("1e-1000")],
)
def test_serialize_decimal_rejects_unrepresentable_values(value: Decimal) -> None:
    with pytest.raises(ValueError):
        serialize_decimal(value)
