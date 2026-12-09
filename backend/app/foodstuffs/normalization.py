def normalize_foodstuff_name(value: str) -> str:
    normalized = value.strip()
    if not normalized:
        raise ValueError("name cannot be blank")
    return normalized


def normalize_foodstuff_optional_text(value: str | None) -> str | None:
    return value.strip() or None if value is not None else None
