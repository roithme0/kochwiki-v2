from collections.abc import Sequence
from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.schemas.errors import (
    AUTHENTICATION_RESPONSES,
    FORBIDDEN_RESPONSE,
    NOT_FOUND_AND_CONFLICT_RESPONSES,
    NOT_FOUND_RESPONSE,
)
from app.foodstuffs.schemas.foodstuff import (
    FoodstuffCreate,
    FoodstuffDetailOut,
    FoodstuffOut,
    FoodstuffUpdate,
)
from app.foodstuffs.services import foodstuffs
from app.identity.dependencies import require_current_user
from app.identity.models.user import User
from app.infrastructure.database.session import get_db, get_write_db

router = APIRouter(
    dependencies=[Depends(require_current_user)],
    responses=AUTHENTICATION_RESPONSES,
)


@router.get("/foodstuffs", response_model=list[FoodstuffOut])
def get_foodstuffs(
    session: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(require_current_user)],
) -> Sequence[FoodstuffOut]:
    return [
        foodstuffs.foodstuff_out(foodstuff)
        for foodstuff in foodstuffs.list_foodstuffs(session, owner_id=user.id)
    ]


@router.get(
    "/foodstuffs/{foodstuff_id}",
    response_model=FoodstuffDetailOut,
    responses=NOT_FOUND_RESPONSE,
)
def get_foodstuff(
    foodstuff_id: int,
    session: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(require_current_user)],
) -> FoodstuffDetailOut:
    foodstuff = foodstuffs.get_foodstuff(session, foodstuff_id)
    return FoodstuffDetailOut(
        **foodstuffs.foodstuff_out(foodstuff).model_dump(),
        isOwner=foodstuff.owner_id == user.id,
    )


@router.post(
    "/foodstuffs",
    response_model=FoodstuffOut,
    status_code=status.HTTP_201_CREATED,
    responses={**NOT_FOUND_AND_CONFLICT_RESPONSES, **FORBIDDEN_RESPONSE},
)
def post_foodstuff(
    payload: FoodstuffCreate,
    session: Annotated[Session, Depends(get_write_db, scope="function")],
    user: Annotated[User, Depends(require_current_user)],
) -> FoodstuffOut:
    foodstuff = foodstuffs.create_foodstuff(session, payload, owner_id=user.id)
    return foodstuffs.foodstuff_out(foodstuff)


@router.patch(
    "/foodstuffs/{foodstuff_id}",
    response_model=FoodstuffOut,
    responses={**NOT_FOUND_AND_CONFLICT_RESPONSES, **FORBIDDEN_RESPONSE},
)
def patch_foodstuff(
    foodstuff_id: int,
    payload: FoodstuffUpdate,
    session: Annotated[Session, Depends(get_write_db, scope="function")],
    user: Annotated[User, Depends(require_current_user)],
) -> FoodstuffOut:
    foodstuff = foodstuffs.update_foodstuff(
        session, foodstuff_id, payload, owner_id=user.id
    )
    return foodstuffs.foodstuff_out(foodstuff)


@router.delete(
    "/foodstuffs/{foodstuff_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={**NOT_FOUND_AND_CONFLICT_RESPONSES, **FORBIDDEN_RESPONSE},
)
def delete_foodstuff(
    foodstuff_id: int,
    session: Annotated[Session, Depends(get_write_db, scope="function")],
    user: Annotated[User, Depends(require_current_user)],
) -> None:
    foodstuffs.delete_foodstuff(session, foodstuff_id, owner_id=user.id)
