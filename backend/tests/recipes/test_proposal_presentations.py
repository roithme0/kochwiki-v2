from http import HTTPStatus

import pytest
from fastapi.testclient import TestClient

from app.core.exceptions import NotFoundError
from app.identity.schemas.user import UserOut
from app.infrastructure.database.session import SessionLocal
from app.recipes.schemas.proposal import RecipeProposalCreate
from app.recipes.services.proposal_presentations import (
    resolve_recipe_proposal_presentation,
)
from app.recipes.services.proposal_store import RecipeProposalStore
from tests.api.test_api import create_foodstuff, create_recipe


def test_proposal_rejects_catalogue_reference_removed_after_creation(
    client: TestClient, signed_in_user: UserOut
) -> None:
    food = create_foodstuff(client)
    saved = create_recipe(client, "Source")
    proposal = RecipeProposalCreate.model_validate(
        {
            "sourceRecipeVersionId": saved["recipeVersionId"],
            "recipe": {
                "name": "Proposal",
                "servings": 2,
                "preptime": 10,
                "ingredients": [
                    {
                        "index": 1,
                        "amount": 100,
                        "foodstuff": {"kind": "existing", "foodstuffId": food["id"]},
                    }
                ],
                "steps": [],
            },
        }
    )
    with SessionLocal() as session:
        store = RecipeProposalStore()
        stored = store.create(session, proposal, user_id=signed_in_user.id)
        assert (
            client.delete(f"/foodstuffs/{food['id']}").status_code
            == HTTPStatus.NO_CONTENT
        )
        with pytest.raises(
            NotFoundError, match=f"Foodstuff with id {food['id']} not found"
        ):
            resolve_recipe_proposal_presentation(
                session, store, stored.proposalId, user_id=signed_in_user.id
            )
