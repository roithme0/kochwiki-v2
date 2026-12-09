from decimal import Decimal
from math import isfinite
from typing import Annotated, TypeVar

from pydantic import BeforeValidator, Field, GetJsonSchemaHandler, PlainSerializer
from pydantic.json_schema import JsonSchemaValue
from pydantic_core import core_schema


def reject_nul_characters(value: object) -> object:
    if isinstance(value, str) and "\x00" in value:
        raise ValueError("must not contain NUL characters")
    return value


def validate_numeric_decimal(value: object) -> Decimal:
    if not isinstance(value, bool) and isinstance(value, (int, float, Decimal)):
        decimal = value if isinstance(value, Decimal) else Decimal(str(value))
        serialize_decimal(decimal)
        return decimal
    raise ValueError("must be a number")


def serialize_decimal(value: Decimal) -> float:
    number = float(value)
    if not isfinite(number):
        raise ValueError("must serialize as a finite JSON number")
    if number == 0 and value != 0:
        raise ValueError("must not underflow to zero during JSON serialization")
    return number


class _NumericDecimalSchema:
    @classmethod
    def __get_pydantic_json_schema__(
        cls, schema: core_schema.CoreSchema, handler: GetJsonSchemaHandler
    ) -> JsonSchemaValue:
        if schema["type"] != "function-before" or schema["schema"]["type"] != "decimal":
            raise TypeError("JsonDecimal requires a Decimal schema")

        decimal = schema["schema"]
        multiple_of = decimal.get("multiple_of")
        result = handler(
            core_schema.float_schema(
                gt=_float_or_none(decimal.get("gt")),
                ge=_float_or_none(decimal.get("ge")),
                lt=_float_or_none(decimal.get("lt")),
                le=_float_or_none(decimal.get("le")),
                multiple_of=_float_or_none(multiple_of),
            )
        )
        decimal_places = decimal.get("decimal_places")
        if decimal_places is not None:
            step = float(Decimal(1).scaleb(-decimal_places))
            if multiple_of is None:
                result["multipleOf"] = step
            else:
                result["allOf"] = [{"multipleOf": step}]
        return result


def _float_or_none(value: Decimal | None) -> float | None:
    return float(value) if value is not None else None


_DecimalT = TypeVar("_DecimalT", bound=Decimal)

# Pass field constraints through the type argument so they reach the Decimal schema.
JsonDecimalOf = Annotated[
    _DecimalT,
    Field(allow_inf_nan=False),
    BeforeValidator(validate_numeric_decimal),
    PlainSerializer(serialize_decimal, return_type=float, when_used="json"),
    _NumericDecimalSchema,
]

JsonDecimal = JsonDecimalOf[Decimal]
