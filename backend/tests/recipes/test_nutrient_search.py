import asyncio
from datetime import date
from decimal import Decimal
from unittest.mock import Mock
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from mcp.server import MCPServer
from sqlalchemy import event

from app.foodstuffs.models.foodstuff import Foodstuff
from app.identity.schemas.user import UserOut
from app.infrastructure.database.session import SessionLocal, engine
from app.infrastructure.embeddings.config import PROFILE, STORAGE_DIMENSIONS
from app.infrastructure.embeddings.embeddings import EmbeddingClient
from app.infrastructure.mcp.recipes import register_recipe_tools
from app.infrastructure.mcp.services import MCPServices
from app.recipes.models.embedding import RecipeEmbedding
from app.recipes.models.recipe import RecipeVersion
from app.recipes.services.proposal_store import RecipeProposalStore
from app.recipes.services.search import RecipeSemanticSearch
from tests.foodstuffs.helpers import create_foodstuff
from tests.nutrient_assertions import assert_no_citations
from tests.recipes.helpers import create_recipe


def test_semantic_search_batches_recipe_nutrients(
    client: TestClient, signed_in_user: UserOut
) -> None:
    vector = [1.0] + [0.0] * (STORAGE_DIMENSIONS - 1)
    provider = Mock()
    provider.embed.return_value = vector
    embeddings = EmbeddingClient(provider)
    foods = [
        create_foodstuff(
            client, name=f"Food {index}", kcal=100 + index, protein=0, fiber=None
        )
        for index in range(3)
    ]
    recipes = [
        create_recipe(client, f"Recipe {index}", food["id"])
        for index, food in enumerate(foods)
    ]
    with SessionLocal.begin() as session:
        for food, recipe in zip(foods, recipes, strict=True):
            item = session.get_one(Foodstuff, food["id"])
            row = next(row for row in item.nutrients if row.nutrient == "kcal")
            row.source_url = "https://example.test/label"
            row.source_consulted_on = date(2024, 1, 1)
            row.source_category = "manufacturer"
            row.is_estimate = False
            version = session.get_one(
                RecipeVersion, UUID(str(recipe["recipeVersionId"]))
            )
            session.add(
                RecipeEmbedding(
                    recipe_version_id=version.version_id,
                    profile=PROFILE,
                    source_text=version.name,
                    vector=vector,
                )
            )
    statements: list[str] = []

    def record(
        conn: object,
        cursor: object,
        statement: str,
        parameters: object,
        context: object,
        executemany: bool,
    ) -> None:
        if (
            statement.lstrip().upper().startswith("SELECT")
            and "foodstuff_nutrient" in statement.lower()
        ):
            statements.append(statement)

    event.listen(engine, "before_cursor_execute", record)
    try:
        recipe_search = RecipeSemanticSearch(SessionLocal, embeddings)
        for limit in (1, 3):
            statements.clear()
            results = recipe_search.search("recipe", limit)
            assert len(results) == limit
            assert results[0].recipe.kcal.status == "exact"
            assert (
                results[0].recipe.kcal.value
                == Decimal(100 + int(results[0].recipe.name[-1])) / 2
            )
            assert results[0].recipe.protein.value == Decimal(0)
            assert results[0].recipe.fiber.status == "unknown"
            assert 0 < len(statements) <= 1
    finally:
        event.remove(engine, "before_cursor_execute", record)


def test_search_recipes_tool_returns_cited_nutrition_without_citations(
    client: TestClient, signed_in_user: UserOut, monkeypatch: pytest.MonkeyPatch
) -> None:
    food = create_foodstuff(client, kcal=101, protein=0, fiber=None)
    recipe = create_recipe(client, "Recipe", food["id"])
    vector = [1.0] + [0.0] * (STORAGE_DIMENSIONS - 1)
    with SessionLocal.begin() as session:
        item = session.get_one(Foodstuff, food["id"])
        row = next(row for row in item.nutrients if row.nutrient == "kcal")
        row.source_url = "https://example.test/label"
        row.source_consulted_on = date(2024, 1, 1)
        row.source_category = "manufacturer"
        row.is_estimate = False
        version = session.get_one(RecipeVersion, UUID(str(recipe["recipeVersionId"])))
        session.add(
            RecipeEmbedding(
                recipe_version_id=version.version_id,
                profile=PROFILE,
                source_text=version.name,
                vector=vector,
            )
        )
    provider = Mock()
    provider.embed.return_value = vector
    search = RecipeSemanticSearch(SessionLocal, EmbeddingClient(provider))
    services = MCPServices(RecipeProposalStore())
    monkeypatch.setattr(services, "get_recipe_search", Mock(return_value=search))
    server = MCPServer("test")
    register_recipe_tools(server, services)
    result = asyncio.run(server.call_tool("search_recipes", {"query": "Recipe"}))
    assert result.structured_content is not None
    assert_no_citations(result.structured_content)
    body = result.structured_content["result"][0]
    assert body["recipeVersionId"] == recipe["recipeVersionId"]
    assert body["kcal"] == {"status": "exact", "value": 50.5}
    assert body["protein"] == {"status": "exact", "value": 0}
    assert body["fiber"] == {"status": "unknown", "value": None}
