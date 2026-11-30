from collections.abc import Callable
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.identity import dependencies
from app.identity.config import SESSION_COOKIE
from app.identity.schemas.oidc import Identity
from app.identity.schemas.user import UserOut
from app.identity.services.sessions import establish_session
from app.identity.services.users import map_identity
from app.infrastructure.database.session import SessionLocal


@pytest.fixture
def provider_user() -> Callable[[str], UserOut]:
    def create(display_name: str) -> UserOut:
        subject = str(uuid4())
        identity = Identity(
            iss="http://localhost:8006/realms/services",
            sub=subject,
            email=f"{subject}@example.invalid",
            email_verified=False,
            displayName=display_name,
            nonce="test-fixture",
        )
        with SessionLocal.begin() as session:
            return UserOut.model_validate(map_identity(session, identity))

    return create


@pytest.fixture
def sign_in(
    monkeypatch: pytest.MonkeyPatch,
    provider_user: Callable[[str], UserOut],
) -> Callable[[TestClient], UserOut]:
    settings = Settings(
        _env_file=None,
        oidc_issuer="http://localhost:8006/realms/services",
        oidc_client_secret="test-client-secret-value-at-least-32-characters",
        oidc_callback_url="http://localhost:8000/api/auth/callback",
    )
    monkeypatch.setattr(dependencies, "get_settings", lambda: settings)

    def authenticate(test_client: TestClient) -> UserOut:
        user = provider_user("Test user")
        with SessionLocal.begin() as session:
            secret, _ = establish_session(session, user.id, None)
        test_client.cookies.clear()
        test_client.cookies.set(SESSION_COOKIE, secret)
        return user

    return authenticate


@pytest.fixture
def signed_in_user(
    client: TestClient, sign_in: Callable[[TestClient], UserOut]
) -> UserOut:
    return sign_in(client)


@pytest.fixture
def authenticated_client(client: TestClient, signed_in_user: UserOut) -> TestClient:
    return client
