import asyncio
from decimal import Decimal
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from mcp.server import MCPServer

from app.foodstuffs.models.category import FoodstuffCategory
from app.foodstuffs.models.foodstuff import Foodstuff
from app.foodstuffs.models.unit import Unit
from app.foodstuffs.services.embeddings import source_text
from app.foodstuffs.services.presentations import foodstuff_summary_out
from app.foodstuffs.services.search import FoodstuffSearchCandidate
from app.identity.schemas.user import UserOut
from app.infrastructure.database.session import SessionLocal
from app.infrastructure.mcp import foodstuffs as mcp_foodstuffs
from app.infrastructure.mcp.authentication import MCPCaller
from app.infrastructure.mcp.foodstuffs import register_foodstuff_tools
from app.infrastructure.mcp.instructions import KOCHWIKI_INSTRUCTIONS
from app.infrastructure.mcp.resources import register_workflow_resources
from app.infrastructure.mcp.services import MCPServices
from app.recipes.services.nutrition import (
    ResolvedNutritionIngredient,
    nutrition_per_serving,
)
from app.recipes.services.proposal_store import RecipeProposalStore
from tests.foodstuffs.helpers import create_foodstuff


def test_category_does_not_change_embedding_or_nutrition() -> None:
    fruit = Foodstuff(
        name="Apple", unit=Unit.G, category=FoodstuffCategory.FRUIT, kcal=Decimal(50)
    )
    frozen = Foodstuff(
        name="Apple", unit=Unit.G, category=FoodstuffCategory.FROZEN, kcal=Decimal(50)
    )
    assert source_text(fruit) == source_text(frozen)
    assert nutrition_per_serving(
        [ResolvedNutritionIngredient(Decimal(100), fruit)], 1
    ) == nutrition_per_serving([ResolvedNutritionIngredient(Decimal(100), frozen)], 1)


def test_registered_category_resource_and_workflows() -> None:
    async def verify() -> None:
        server = MCPServer("test")
        register_workflow_resources(server)
        uri = "kochwiki://reference/foodstuff-categories"
        assert uri in [str(item.uri) for item in await server.list_resources()]
        contents = await server.read_resource(uri)
        text = next(iter(contents)).content
        for category in FoodstuffCategory:
            assert category.value in text
        for workflow in (
            "kochwiki://workflows/foodstuff-creation",
            "kochwiki://workflows/recipe-updates",
        ):
            guidance = next(iter(await server.read_resource(workflow))).content
            assert uri in guidance
        assert uri in KOCHWIKI_INSTRUCTIONS

    asyncio.run(verify())


@pytest.mark.parametrize("category", ["FROZEN", None])
def test_mcp_foodstuff_read(
    client: TestClient,
    signed_in_user: UserOut,
    monkeypatch: pytest.MonkeyPatch,
    category: str | None,
) -> None:
    food = create_foodstuff(client, category=category)
    with SessionLocal() as session:
        summary = foodstuff_summary_out(session.get_one(Foodstuff, food["id"]))
    search = Mock()
    search.search.return_value = [FoodstuffSearchCandidate(summary, 0.1)]
    monkeypatch.setattr(
        mcp_foodstuffs, "current_caller", lambda: MCPCaller(user_id=signed_in_user.id)
    )

    async def verify() -> None:
        server = MCPServer("test")
        services = MCPServices(RecipeProposalStore())
        monkeypatch.setattr(services, "get_foodstuff_search", Mock(return_value=search))
        register_foodstuff_tools(server, services)
        result = await server.call_tool("get_foodstuff", {"foodstuff_id": food["id"]})
        assert result.structured_content is not None
        assert result.structured_content["category"] == category
        result = await server.call_tool("search_foodstuffs", {"query": "Oats"})
        assert result.structured_content is not None
        assert result.structured_content["result"][0]["category"] == category

    asyncio.run(verify())
