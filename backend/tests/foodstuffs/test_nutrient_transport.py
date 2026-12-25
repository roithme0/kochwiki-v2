import asyncio
from unittest.mock import Mock

import pytest
from mcp.server import MCPServer

from app.foodstuffs.models.embedding import FoodstuffEmbedding
from app.foodstuffs.models.foodstuff import Foodstuff
from app.foodstuffs.services.embeddings import source_text
from app.foodstuffs.services.search import FoodstuffSemanticSearch
from app.identity.schemas.user import UserOut
from app.infrastructure.database.session import SessionLocal
from app.infrastructure.embeddings.config import PROFILE, STORAGE_DIMENSIONS
from app.infrastructure.embeddings.embeddings import EmbeddingClient
from app.infrastructure.mcp import foodstuffs as mcp_foodstuffs
from app.infrastructure.mcp.authentication import MCPCaller
from app.infrastructure.mcp.foodstuffs import register_foodstuff_tools
from app.infrastructure.mcp.recipes import register_recipe_tools
from app.infrastructure.mcp.services import MCPServices
from app.recipes.services.proposal_store import RecipeProposalStore
from tests.foodstuffs.nutrient_helpers import assert_numeric_contract
from tests.nutrient_assertions import assert_no_citations


@pytest.fixture
def foodstuff_server(
    signed_in_user: UserOut, monkeypatch: pytest.MonkeyPatch
) -> MCPServer:
    monkeypatch.setattr(
        mcp_foodstuffs, "current_caller", lambda: MCPCaller(user_id=signed_in_user.id)
    )
    server = MCPServer("test")
    register_foodstuff_tools(server, MCPServices(RecipeProposalStore()))
    return server


def test_get_foodstuff_numeric_contract(
    foodstuff_server: MCPServer, cited_food: dict
) -> None:
    result = asyncio.run(
        foodstuff_server.call_tool("get_foodstuff", {"foodstuff_id": cited_food["id"]})
    )
    assert result.structured_content is not None
    assert_numeric_contract(result.structured_content)


def test_search_foodstuffs_numeric_contract(
    signed_in_user: UserOut, monkeypatch: pytest.MonkeyPatch, cited_food: dict
) -> None:
    item_id = cited_food["id"]
    vector = [1.0] + [0.0] * (STORAGE_DIMENSIONS - 1)
    with SessionLocal.begin() as session:
        item = session.get_one(Foodstuff, item_id)
        session.add(
            FoodstuffEmbedding(
                foodstuff_id=item.id,
                profile=PROFILE,
                source_text=source_text(item),
                vector=vector,
            )
        )
    provider = Mock()
    provider.embed.return_value = vector
    search = FoodstuffSemanticSearch(
        SessionLocal, EmbeddingClient(provider), owner_id=signed_in_user.id
    )
    monkeypatch.setattr(
        mcp_foodstuffs, "current_caller", lambda: MCPCaller(user_id=signed_in_user.id)
    )
    services = MCPServices(RecipeProposalStore())
    monkeypatch.setattr(services, "get_foodstuff_search", Mock(return_value=search))
    server = MCPServer("test")
    register_foodstuff_tools(server, services)
    result = asyncio.run(server.call_tool("search_foodstuffs", {"query": "Oats"}))
    assert result.structured_content is not None
    assert_no_citations(result.structured_content)
    body = next(
        item for item in result.structured_content["result"] if item["id"] == item_id
    )
    assert_numeric_contract(body)


def test_fill_foodstuff_numeric_contract(
    foodstuff_server: MCPServer, cited_food: dict
) -> None:
    result = asyncio.run(
        foodstuff_server.call_tool(
            "fill_foodstuff_nutrition",
            {
                "foodstuff_id": cited_food["id"],
                "expected": {
                    key: cited_food[key] for key in ("name", "brand", "details", "unit")
                },
                "nutrition": {"protein": 5, "fiber": 2},
            },
        )
    )
    assert result.structured_content is not None
    body = result.structured_content
    assert body["applied"] == ["fiber"]
    assert body["retained"] == ["protein"]
    assert_no_citations(body)
    assert_numeric_contract(body["foodstuff"], fiber=2)


def test_update_foodstuff_numeric_contract(
    foodstuff_server: MCPServer, cited_food: dict
) -> None:
    result = asyncio.run(
        foodstuff_server.call_tool(
            "update_foodstuff",
            {"foodstuff_id": cited_food["id"], "changes": {"fat": 8}},
        )
    )
    assert result.structured_content is not None
    assert_numeric_contract(result.structured_content, fat=8)


def test_create_foodstuff_numeric_contract(foodstuff_server: MCPServer) -> None:
    result = asyncio.run(
        foodstuff_server.call_tool(
            "create_foodstuff",
            {
                "foodstuff": {
                    "name": "MCP Food",
                    "unit": "G",
                    "kcal": 1.2345,
                    "protein": 0,
                }
            },
        )
    )
    assert result.structured_content is not None
    assert_numeric_contract(result.structured_content, carbs=None, fat=None)


def test_foodstuff_and_recipe_tool_schemas_exclude_citations() -> None:
    async def verify() -> None:
        server = MCPServer("test")
        services = MCPServices(RecipeProposalStore())
        register_foodstuff_tools(server, services)
        register_recipe_tools(server, services)
        tools = {tool.name: tool for tool in await server.list_tools()}
        affected = {
            "get_foodstuff",
            "search_foodstuffs",
            "fill_foodstuff_nutrition",
            "update_foodstuff",
            "create_foodstuff",
            "search_recipes",
            "get_recipe_lineage",
            "create_recipe_proposal",
            "get_recipe_proposal",
            "save_recipe_proposal",
        }
        assert affected <= tools.keys()
        for name in sorted(affected):
            tool = tools[name]
            assert tool.input_schema
            assert tool.output_schema
            assert_no_citations(tool.input_schema)
            assert_no_citations(tool.output_schema)

    asyncio.run(verify())
