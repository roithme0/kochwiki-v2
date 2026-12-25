import asyncio
from http import HTTPStatus

import pytest
from fastapi.testclient import TestClient
from mcp.server import MCPServer

from app.core.exceptions import NotFoundError
from app.identity.schemas.user import UserOut
from app.infrastructure.database.session import SessionLocal
from app.infrastructure.mcp import recipes as mcp_recipes
from app.infrastructure.mcp.authentication import MCPCaller
from app.infrastructure.mcp.recipes import register_recipe_tools
from app.infrastructure.mcp.services import MCPServices
from app.recipes.schemas.proposal import RecipeProposalCreate
from app.recipes.services.proposal_presentations import (
    resolve_recipe_proposal_presentation,
)
from app.recipes.services.proposal_store import RecipeProposalStore
from tests.foodstuffs.helpers import create_foodstuff
from tests.recipes.helpers import create_recipe


def test_categories_flow_from_proposal_preview_to_saved_foodstuffs(
    client: TestClient, signed_in_user: UserOut, monkeypatch: pytest.MonkeyPatch
) -> None:
    food = create_foodstuff(client, category="FRUIT")
    source = create_recipe(client, "Source")
    proposal = RecipeProposalCreate.model_validate(
        {
            "sourceRecipeVersionId": source["recipeVersionId"],
            "recipe": {
                "name": "Proposal",
                "servings": 2,
                "preptime": 10,
                "ingredients": [
                    {
                        "index": 1,
                        "amount": 10,
                        "foodstuff": {"kind": "existing", "foodstuffId": food["id"]},
                    },
                    {
                        "index": 2,
                        "amount": 20,
                        "foodstuff": {
                            "kind": "temporary",
                            "definition": {
                                "name": "Frozen apple",
                                "unit": "G",
                                "category": "FROZEN",
                            },
                        },
                    },
                    {
                        "index": 3,
                        "amount": 30,
                        "foodstuff": {
                            "kind": "temporary",
                            "definition": {"name": "Fish", "unit": "G"},
                        },
                    },
                ],
                "steps": [],
            },
        }
    )
    store = client.app.state.recipe_proposals
    with SessionLocal() as session:
        stored = store.create(session, proposal, user_id=signed_in_user.id)
    assert (
        client.patch(
            f"/foodstuffs/{food['id']}", json={"category": "VEGETABLES"}
        ).status_code
        == HTTPStatus.OK
    )
    with SessionLocal() as session:
        presentation = resolve_recipe_proposal_presentation(
            session, store, stored.proposalId, user_id=signed_in_user.id
        )
    assert [item.foodstuff.category for item in presentation.ingredients] == [
        "VEGETABLES",
        "FROZEN",
        None,
    ]
    monkeypatch.setattr(
        mcp_recipes, "current_caller", lambda: MCPCaller(user_id=signed_in_user.id)
    )

    async def resolve_through_mcp() -> None:
        server = MCPServer("test")
        register_recipe_tools(server, MCPServices(store))
        result = await server.call_tool(
            "get_recipe_proposal", {"proposal_id": str(stored.proposalId)}
        )
        assert result.structured_content is not None
        ingredients = result.structured_content["presentation"]["ingredients"]
        assert [item["foodstuff"]["category"] for item in ingredients] == [
            "VEGETABLES",
            "FROZEN",
            None,
        ]

    asyncio.run(resolve_through_mcp())
    saved = client.post(f"/recipe-proposals/{stored.proposalId}/save")
    assert saved.status_code == HTTPStatus.OK
    assert [item["foodstuff"]["category"] for item in saved.json()["ingredients"]] == [
        "VEGETABLES",
        "FROZEN",
        None,
    ]
    assert client.get(f"/foodstuffs/{food['id']}").json()["category"] == "VEGETABLES"


@pytest.mark.parametrize("invalid", ["UNKNOWN", 42])
def test_proposal_rejects_invalid_temporary_category(invalid: object) -> None:
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        RecipeProposalCreate.model_validate(
            {
                "sourceRecipeVersionId": "00000000-0000-4000-8000-000000000001",
                "recipe": {
                    "name": "Recipe",
                    "servings": 1,
                    "preptime": None,
                    "steps": [],
                    "ingredients": [
                        {
                            "index": 1,
                            "amount": 1,
                            "foodstuff": {
                                "kind": "temporary",
                                "definition": {
                                    "name": "Fish",
                                    "unit": "G",
                                    "category": invalid,
                                },
                            },
                        }
                    ],
                },
            }
        )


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
