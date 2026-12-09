from decimal import Decimal
from typing import Annotated

import pytest
from pydantic import Field, TypeAdapter, ValidationError
from pydantic.json_schema import JsonSchemaMode

from app.core.schemas.common import (
    JsonDecimalOf,
    serialize_decimal,
    validate_numeric_decimal,
)

_constrained_decimal = TypeAdapter(
    JsonDecimalOf[
        Annotated[
            Decimal, Field(gt=Decimal("-7.25"), le=Decimal("12.34"), decimal_places=3)
        ]
    ]
)


@pytest.mark.parametrize("mode", ["validation", "serialization"])
def test_constrained_json_decimal_schema_exposes_numeric_limits(
    mode: JsonSchemaMode,
) -> None:
    assert _constrained_decimal.json_schema(mode=mode) == {
        "type": "number",
        "exclusiveMinimum": -7.25,
        "maximum": 12.34,
        "multipleOf": 0.001,
    }


@pytest.mark.parametrize(
    "value",
    [
        pytest.param(b"-7.25", id="exclusive-lower-bound"),
        pytest.param(b"12.341", id="above-upper-bound"),
        pytest.param(b"0.0001", id="excess-precision"),
        pytest.param(b'"1.125"', id="string"),
        pytest.param(b"true", id="boolean"),
    ],
)
def test_constrained_json_decimal_rejects_invalid_json(value: bytes) -> None:
    with pytest.raises(ValidationError):
        _constrained_decimal.validate_json(value, strict=True)


@pytest.mark.parametrize(
    ("value", "expected"),
    [(b"12.3400", Decimal("12.34")), (b"-7.249", Decimal("-7.249"))],
)
def test_constrained_json_decimal_accepts_numbers_at_limits(
    value: bytes, expected: Decimal
) -> None:
    result = _constrained_decimal.validate_json(value, strict=True)

    assert isinstance(result, Decimal)
    assert result == expected


def test_constrained_json_decimal_serializes_as_a_json_number() -> None:
    assert _constrained_decimal.dump_json(Decimal("1.125")) == b"1.125"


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
