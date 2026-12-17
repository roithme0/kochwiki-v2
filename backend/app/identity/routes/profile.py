from http import HTTPStatus
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import update

from app.identity.config import AGENT_NOTE_MAX_LENGTH
from app.identity.dependencies import HEADERS, require_current_user
from app.identity.models.user import User
from app.infrastructure.database.session import SessionLocal

router = APIRouter(prefix="/profile", tags=["profile"])


class ProfileOut(BaseModel):
    agent_note: str | None


class ProfileUpdate(BaseModel):
    agent_note: str = Field(max_length=AGENT_NOTE_MAX_LENGTH, pattern=r"^[^\x00]*$")


def require_expected_profile_user(
    user: Annotated[User, Depends(require_current_user)],
    expected_user_id: Annotated[int, Header(alias="X-KochWiki-Profile-User-Id", gt=0)],
) -> User:
    # Reject requests from a stale profile page after the session switches accounts.
    if user.id != expected_user_id:
        raise HTTPException(
            status_code=HTTPStatus.CONFLICT,
            detail="The active session has changed.",
            headers=HEADERS,
        )
    return user


@router.get(
    "",
    responses={
        401: {"description": "Invalid or expired session"},
        409: {"description": "The active session has changed"},
    },
)
def get_profile(
    user: Annotated[User, Depends(require_expected_profile_user)],
) -> ProfileOut:
    return ProfileOut(agent_note=user.agent_note)


@router.put(
    "",
    responses={
        401: {"description": "Invalid or expired session"},
        403: {"description": "Missing or untrusted Origin"},
        409: {"description": "The active session has changed"},
    },
)
def update_profile(
    data: ProfileUpdate, user: Annotated[User, Depends(require_expected_profile_user)]
) -> ProfileOut:
    note = data.agent_note or None
    with SessionLocal.begin() as session:
        session.execute(update(User).where(User.id == user.id).values(agent_note=note))
    return ProfileOut(agent_note=note)
