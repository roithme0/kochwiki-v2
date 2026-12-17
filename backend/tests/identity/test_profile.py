from collections.abc import Callable
from http import HTTPStatus

import pytest
from fastapi.testclient import TestClient

from app.identity.schemas.oidc import Identity
from app.identity.schemas.user import UserOut
from app.identity.services.users import map_identity
from app.infrastructure.database.session import SessionLocal
from app.main import create_app

PROFILE_URL = "/profile"


def expected_account_header(user_id: int) -> dict[str, str]:
    return {"X-KochWiki-Profile-User-Id": str(user_id)}


def test_save_note_at_length_limit(
    authenticated_client: TestClient, signed_in_user: UserOut
) -> None:
    headers = expected_account_header(signed_in_user.id)
    note = " \n" + "🥕" * 1997 + " "
    assert authenticated_client.get(PROFILE_URL, headers=headers).json() == {
        "agent_note": None
    }

    saved = authenticated_client.put(
        PROFILE_URL, headers=headers, json={"agent_note": note}
    )
    assert saved.status_code == HTTPStatus.OK
    assert saved.json() == {"agent_note": note}
    assert authenticated_client.get(PROFILE_URL, headers=headers).json() == {
        "agent_note": note
    }


def test_reject_overlong_note_preserves_saved_note(
    authenticated_client: TestClient, signed_in_user: UserOut
) -> None:
    headers = expected_account_header(signed_in_user.id)
    note = "saved note"
    assert (
        authenticated_client.put(
            PROFILE_URL, headers=headers, json={"agent_note": note}
        ).status_code
        == HTTPStatus.OK
    )

    rejected = authenticated_client.put(
        PROFILE_URL, headers=headers, json={"agent_note": "x" * 2001}
    )
    assert rejected.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    assert authenticated_client.get(PROFILE_URL, headers=headers).json() == {
        "agent_note": note
    }


def test_clear_note(authenticated_client: TestClient, signed_in_user: UserOut) -> None:
    headers = expected_account_header(signed_in_user.id)
    assert (
        authenticated_client.put(
            PROFILE_URL, headers=headers, json={"agent_note": "saved note"}
        ).status_code
        == HTTPStatus.OK
    )

    cleared = authenticated_client.put(
        PROFILE_URL, headers=headers, json={"agent_note": ""}
    )
    assert cleared.status_code == HTTPStatus.OK
    assert cleared.json() == {"agent_note": None}
    assert authenticated_client.get(PROFILE_URL, headers=headers).json() == {
        "agent_note": None
    }


@pytest.mark.parametrize("origin", ["null", "https://other.example.invalid"])
def test_profile_rejects_untrusted_write_origin(
    client: TestClient, sign_in: Callable[[TestClient], UserOut], origin: str
) -> None:
    user = sign_in(client)
    headers = expected_account_header(user.id)
    denied = client.put(
        PROFILE_URL,
        headers={**headers, "Origin": origin},
        json={"agent_note": "Denied"},
    )
    assert denied.status_code == HTTPStatus.FORBIDDEN
    assert client.get(PROFILE_URL, headers=headers).json() == {"agent_note": None}


def test_profile_requires_session(
    client: TestClient, sign_in: Callable[[TestClient], UserOut]
) -> None:
    headers = expected_account_header(sign_in(client).id)
    client.cookies.clear()
    assert (
        client.get(PROFILE_URL, headers=headers).status_code == HTTPStatus.UNAUTHORIZED
    )
    assert (
        client.put(
            PROFILE_URL, headers=headers, json={"agent_note": "Denied"}
        ).status_code
        == HTTPStatus.UNAUTHORIZED
    )


def test_session_account_selects_note(
    client: TestClient, sign_in: Callable[[TestClient], UserOut]
) -> None:
    first = expected_account_header(sign_in(client).id)
    assert (
        client.put(
            PROFILE_URL, headers=first, json={"agent_note": "First note"}
        ).status_code
        == HTTPStatus.OK
    )

    with TestClient(create_app(), headers=dict(client.headers)) as other:
        second = expected_account_header(sign_in(other).id)
        assert (
            other.put(
                PROFILE_URL, headers=second, json={"agent_note": "Second note"}
            ).status_code
            == HTTPStatus.OK
        )
        assert client.get(PROFILE_URL, headers=first).json() == {
            "agent_note": "First note"
        }
        assert other.get(PROFILE_URL, headers=second).json() == {
            "agent_note": "Second note"
        }


def test_profile_rejects_stale_account(
    client: TestClient, sign_in: Callable[[TestClient], UserOut]
) -> None:
    first = expected_account_header(sign_in(client).id)
    assert (
        client.put(
            PROFILE_URL, headers=first, json={"agent_note": "First note"}
        ).status_code
        == HTTPStatus.OK
    )

    with TestClient(create_app(), headers=dict(client.headers)) as other:
        second = expected_account_header(sign_in(other).id)
        assert (
            other.put(
                PROFILE_URL, headers=second, json={"agent_note": "Second note"}
            ).status_code
            == HTTPStatus.OK
        )
        rejected_read = other.get(PROFILE_URL, headers=first)
        rejected_write = other.put(
            PROFILE_URL, headers=first, json={"agent_note": "Stale draft"}
        )
        for rejected in (rejected_read, rejected_write):
            assert rejected.status_code == HTTPStatus.CONFLICT
            assert "Second note" not in rejected.text
        assert other.get(PROFILE_URL, headers=second).json() == {
            "agent_note": "Second note"
        }
        assert client.get(PROFILE_URL, headers=first).json() == {
            "agent_note": "First note"
        }


def test_provider_identity_refresh_retains_note(
    authenticated_client: TestClient, signed_in_user: UserOut
) -> None:
    headers = expected_account_header(signed_in_user.id)
    saved = authenticated_client.put(
        PROFILE_URL, headers=headers, json={"agent_note": "Vegetarian"}
    )
    assert saved.status_code == HTTPStatus.OK

    with SessionLocal.begin() as session:
        refreshed = map_identity(
            session,
            Identity(
                iss=signed_in_user.issuer,
                sub=signed_in_user.subject,
                email="refreshed@example.invalid",
                email_verified=False,
                displayName="Refreshed name",
                nonce="test-fixture",
            ),
        )
        assert refreshed.id == signed_in_user.id
        assert refreshed.display_name == "Refreshed name"
        assert refreshed.email == "refreshed@example.invalid"
    assert authenticated_client.get(PROFILE_URL, headers=headers).json() == {
        "agent_note": "Vegetarian"
    }
