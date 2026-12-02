import pytest

from app.core.urls import validate_http_origin, validate_http_url


@pytest.mark.parametrize(
    "value",
    [
        "https://example.com",
        "http://file-storage:3900",
        "http://localhost:8000",
        "http://127.0.0.1:1",
        "https://[::1]:65535",
        "https://example.com/path?value=1#section",
    ],
)
def test_validate_http_url_accepts_valid_urls(value: str) -> None:
    assert validate_http_url(value).geturl() == value


@pytest.mark.parametrize(
    "value",
    [
        "",
        "example.com",
        "//example.com",
        "ftp://example.com",
        "http:///path",
        "https://user:secret@example.com",
        "https://@example.com",
        "https://example.com:bad",
        "https://example.com:0",
        "https://example.com:65536",
        "https://[::1",
        " https://example.com",
        "https://exam\nple.com",
        "https://example.com/with space",
        "\x00https://example.com",
        "https://example.com/\x7f",
    ],
)
def test_validate_http_url_rejects_invalid_urls(value: str) -> None:
    with pytest.raises(ValueError):
        validate_http_url(value)


@pytest.mark.parametrize(
    ("value", "allow_trailing_slash"),
    [
        ("https://example.com", False),
        ("http://localhost:8000", False),
        ("https://example.com/", True),
    ],
)
def test_validate_http_origin_accepts_valid_origins(
    value: str, allow_trailing_slash: bool
) -> None:
    assert (
        validate_http_origin(value, allow_trailing_slash=allow_trailing_slash).geturl()
        == value
    )


@pytest.mark.parametrize(
    ("value", "allow_trailing_slash"),
    [
        ("https://example.com/", False),
        ("https://example.com/path", True),
        ("https://example.com//", True),
        ("https://example.com?query=1", True),
        ("https://example.com?", True),
        ("https://example.com#section", True),
        ("https://example.com#", True),
        ("ftp://example.com", False),
    ],
)
def test_validate_http_origin_rejects_invalid_origins(
    value: str, allow_trailing_slash: bool
) -> None:
    with pytest.raises(ValueError):
        validate_http_origin(value, allow_trailing_slash=allow_trailing_slash)
