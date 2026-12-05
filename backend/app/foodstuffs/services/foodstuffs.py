from collections.abc import Iterable, Sequence
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.foodstuffs.models.foodstuff import Foodstuff
from app.foodstuffs.schemas.foodstuff import (
    FoodstuffCreate,
    FoodstuffUpdate,
)
from app.foodstuffs.schemas.nutrition_enrichment import (
    FoodstuffIdentity,
    NutritionFill,
    NutritionFillResult,
)
from app.foodstuffs.services.embeddings import mark_foodstuff_refresh, source_text
from app.foodstuffs.services.presentations import foodstuff_out
from app.images.models import ImageAsset, ImageKind
from app.infrastructure.database.integrity import flush_for_unique_conflict
from app.recipes.models.recipe import Ingredient


def list_foodstuffs(session: Session, *, owner_id: int) -> Sequence[Foodstuff]:
    statement = (
        select(Foodstuff)
        .where(Foodstuff.owner_id == owner_id)
        .options(selectinload(Foodstuff.ingredients))
        .order_by(Foodstuff.id)
    )
    return session.scalars(
        statement, execution_options={"kochwiki_query_name": "List foodstuffs"}
    ).all()


def get_foodstuff(session: Session, foodstuff_id: int) -> Foodstuff:
    statement = (
        select(Foodstuff)
        .options(selectinload(Foodstuff.ingredients))
        .where(Foodstuff.id == foodstuff_id)
    )
    foodstuff = session.scalar(
        statement, execution_options={"kochwiki_query_name": "Get foodstuff by ID"}
    )
    if foodstuff is None:
        raise NotFoundError(f"Foodstuff with id {foodstuff_id} not found")
    return foodstuff


def create_foodstuff(
    session: Session, payload: FoodstuffCreate, *, owner_id: int
) -> Foodstuff:
    _validate_image(session, payload.imageId, owner_id=owner_id)
    foodstuff = Foodstuff(
        **payload.model_dump(exclude={"imageId"}),
        image_id=payload.imageId,
        owner_id=owner_id,
    )
    session.add(foodstuff)
    flush_for_unique_conflict(
        session,
        "uq_foodstuff_owner_name_brand",
        "A foodstuff with the same name and brand already exists",
    )
    mark_foodstuff_refresh(session, foodstuff.id)
    return get_foodstuff(session, foodstuff.id)


def update_foodstuff(
    session: Session, foodstuff_id: int, payload: FoodstuffUpdate, *, owner_id: int
) -> Foodstuff:
    foodstuff = _get_foodstuff_for_update(session, foodstuff_id)
    require_foodstuff_owner(foodstuff, owner_id)
    if "imageId" in payload.model_fields_set and payload.imageId != foodstuff.image_id:
        _validate_image(session, payload.imageId, owner_id=owner_id)
    previous_input = source_text(foodstuff)
    for field_name, value in payload.model_dump(
        exclude_unset=True, exclude={"imageId"}
    ).items():
        setattr(foodstuff, field_name, value)
    if "imageId" in payload.model_fields_set:
        foodstuff.image_id = payload.imageId
    flush_for_unique_conflict(
        session,
        "uq_foodstuff_owner_name_brand",
        "A foodstuff with the same name and brand already exists",
    )
    if previous_input != source_text(foodstuff):
        mark_foodstuff_refresh(session, foodstuff.id)
    return get_foodstuff(session, foodstuff.id)


def _get_foodstuff_for_update(session: Session, foodstuff_id: int) -> Foodstuff:
    foodstuff = session.scalar(
        select(Foodstuff)
        .where(Foodstuff.id == foodstuff_id)
        .options(selectinload(Foodstuff.ingredients))
        .with_for_update()
        .execution_options(populate_existing=True),
        execution_options={"kochwiki_query_name": "Lock foodstuff by ID"},
    )
    if foodstuff is None:
        raise NotFoundError(f"Foodstuff with id {foodstuff_id} not found")
    return foodstuff


def fill_foodstuff_nutrition(
    session: Session,
    foodstuff_id: int,
    expected: FoodstuffIdentity,
    nutrition: NutritionFill,
    *,
    owner_id: int,
) -> NutritionFillResult:
    foodstuff = _get_foodstuff_for_update(session, foodstuff_id)
    require_foodstuff_owner(foodstuff, owner_id)
    if (foodstuff.name, foodstuff.brand, foodstuff.details, foodstuff.unit) != (
        expected.name,
        expected.brand,
        expected.details,
        expected.unit,
    ):
        raise ConflictError(
            "Foodstuff identity or unit changed; retrieve it and research again"
        )
    applied, retained = foodstuff.fill_missing_nutrition(nutrition.supplied_values())
    session.flush()
    return NutritionFillResult(
        foodstuff=foodstuff_out(foodstuff), applied=applied, retained=retained
    )


def require_foodstuff_owner(foodstuff: Foodstuff, owner_id: int) -> None:
    if foodstuff.owner_id != owner_id:
        raise ForbiddenError(
            "Only the foodstuff owner may modify or use this foodstuff"
        )


def owned_foodstuffs_by_id(
    session: Session, foodstuff_ids: Iterable[int], *, owner_id: int
) -> dict[int, Foodstuff]:
    requested = set(foodstuff_ids)
    if not requested:
        return {}
    found = {
        foodstuff.id: foodstuff
        for foodstuff in session.scalars(
            select(Foodstuff).where(Foodstuff.id.in_(requested)),
            execution_options={"kochwiki_query_name": "Get foodstuffs by IDs"},
        )
    }
    missing = sorted(requested - found.keys())
    if missing:
        raise NotFoundError(f"Foodstuff with id {missing[0]} not found")
    for foodstuff in found.values():
        require_foodstuff_owner(foodstuff, owner_id)
    return found


def _validate_image(session: Session, image_id: UUID | None, *, owner_id: int) -> None:
    if image_id is not None:
        image = session.get(
            ImageAsset,
            image_id,
            execution_options={"kochwiki_query_name": "Get image asset by ID"},
        )
        if image is None or image.kind != ImageKind.FOODSTUFF:
            raise NotFoundError(f"Foodstuff image with id {image_id} not found")
        if image.uploader_id != owner_id:
            raise ForbiddenError(
                "Only images uploaded by the foodstuff owner may be attached"
            )


def delete_foodstuff(session: Session, foodstuff_id: int, *, owner_id: int) -> None:
    foodstuff = get_foodstuff(session, foodstuff_id)
    require_foodstuff_owner(foodstuff, owner_id)
    usage_count = session.scalar(
        select(func.count())
        .select_from(Ingredient)
        .where(Ingredient.foodstuff_id == foodstuff.id),
        execution_options={"kochwiki_query_name": "Count ingredient uses of foodstuff"},
    )
    if usage_count and usage_count > 0:
        raise ConflictError("Foodstuff cannot be deleted while it is used by a recipe")
    session.delete(foodstuff)
    session.flush()
