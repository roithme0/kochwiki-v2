import pytest
from pydantic import ValidationError

from app.core.config import Settings


@pytest.mark.parametrize("value", ["", "   ", "\t\n"])
def test_app_version_rejects_empty_after_trimming(value: str) -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, csrf_trusted_origins="", app_version=value)


@pytest.mark.parametrize(
    ("value", "expected"),
    [("1.2.3", "1.2.3"), ("  v1.2.3  ", "v1.2.3")],
)
def test_app_version_trims_whitespace(value: str, expected: str) -> None:
    settings = Settings(_env_file=None, csrf_trusted_origins="", app_version=value)

    assert settings.app_version == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("", []),
        ("https://google.com", ["https://google.com"]),
        (
            "https://google.com,https://example.com",
            ["https://google.com", "https://example.com"],
        ),
        (
            " https://google.com, , https://example.com, ",
            ["https://google.com", "https://example.com"],
        ),
    ],
)
def test_trusted_origins_are_parsed(value: str, expected: list[str]) -> None:
    settings = Settings(_env_file=None, app_version="1.2.3", csrf_trusted_origins=value)

    assert settings.csrf_trusted_origins == value
    assert settings.csrf_trusted_origin_list == expected


@pytest.mark.parametrize(
    "value",
    [
        "htps://example.com",
        "https://google.com, htps://example.com",
        "*",
        "https://google.com, *",
        "https://*.example.com",
        "https://google.com, https://*.example.com",
        "http://localhost:4202/",
        "http://localhost:4202/path",
        "null",
        "https://name:password@example.com",
        "https://example.com?",
        "https://example.com#",
        "http://localhost:bad",
    ],
)
def test_trusted_origins_reject_invalid_entries(value: str) -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, app_version="1.2.3", csrf_trusted_origins=value)
