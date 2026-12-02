from datetime import UTC, datetime
from http import HTTPStatus
from typing import Annotated
from urllib.parse import urlsplit

from fastapi import HTTPException, Request, Response, Security
from fastapi.responses import JSONResponse
from fastapi.security import APIKeyCookie

from app.core.config import get_settings
from app.identity.config import (
    SESSION_COOKIE,
    SESSION_COOKIE_PATH,
    SESSION_LIFETIME_SECONDS,
    get_oidc_settings,
)
from app.identity.models.user import User
from app.identity.services.oidc import OIDCLogin
from app.identity.services.sessions import authenticated_user
from app.infrastructure.database.session import SessionLocal

session_cookie = APIKeyCookie(name=SESSION_COOKIE, auto_error=False)
HEADERS = {
    "Cache-Control": "no-store",
    "Pragma": "no-cache",
    "Referrer-Policy": "no-referrer",
    "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'; base-uri 'none'",
    "X-Content-Type-Options": "nosniff",
}


def login_service() -> OIDCLogin | None:
    config = get_oidc_settings()
    return OIDCLogin(config) if config.oidc_issuer else None


def set_session_cookie(
    response: Response, secret: str, expires: datetime, secure: bool
) -> None:
    response.set_cookie(
        SESSION_COOKIE,
        secret,
        max_age=SESSION_LIFETIME_SECONDS,
        expires=expires.astimezone(UTC),
        path=SESSION_COOKIE_PATH,
        secure=secure,
        httponly=True,
        samesite="lax",
    )


def unauthenticated(secure: bool) -> JSONResponse:
    response = JSONResponse(
        {"detail": "Authentication required."},
        status_code=HTTPStatus.UNAUTHORIZED,
        headers=HEADERS,
    )
    response.delete_cookie(
        SESSION_COOKIE,
        path=SESSION_COOKIE_PATH,
        secure=secure,
        httponly=True,
        samesite="lax",
    )
    return response


def _origin(url: str) -> tuple[str, str | None, int]:
    parsed = urlsplit(url)
    return (
        parsed.scheme,
        parsed.hostname,
        (
            parsed.port
            if parsed.port is not None
            else (443 if parsed.scheme == "https" else 80)
        ),
    )


def require_trusted_origin(request: Request, callback_url: str) -> None:
    origins = request.headers.getlist("origin")
    allowed_origins = [callback_url, *get_settings().csrf_trusted_origin_list]
    trusted = False
    if len(origins) == 1:
        try:
            supplied = urlsplit(origins[0])
            trusted = (
                not any(ord(character) <= 32 for character in origins[0])
                and supplied.scheme in ("http", "https")
                and supplied.username is None
                and supplied.password is None
                and "?" not in origins[0]
                and "#" not in origins[0]
                and not supplied.path
                and not supplied.query
                and not supplied.fragment
                and any(
                    _origin(origins[0]) == _origin(allowed)
                    for allowed in allowed_origins
                )
            )
        except ValueError:
            pass
    if not trusted:
        raise HTTPException(
            status_code=HTTPStatus.FORBIDDEN,
            detail="Untrusted request origin.",
            headers=HEADERS,
        )


def require_current_user(
    request: Request,
    response: Response,
    secret: Annotated[str | None, Security(session_cookie)],
) -> User:
    service = login_service()
    if service is None:
        raise HTTPException(
            status_code=HTTPStatus.SERVICE_UNAVAILABLE,
            detail="Login is not configured.",
            headers=HEADERS,
        )
    with SessionLocal.begin() as session:
        authenticated = authenticated_user(session, secret)
        if authenticated is None:
            raise HTTPException(
                status_code=HTTPStatus.UNAUTHORIZED,
                detail="Authentication required.",
                headers={
                    **HEADERS,
                    "Set-Cookie": unauthenticated(service.secure_cookie).headers[
                        "set-cookie"
                    ],
                },
            )
        user, expires = authenticated
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            require_trusted_origin(request, service.callback_url)
    assert secret is not None
    response.headers.update(HEADERS)
    set_session_cookie(response, secret, expires, service.secure_cookie)
    return user
