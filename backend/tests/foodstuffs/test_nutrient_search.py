from datetime import date
from decimal import Decimal
from unittest.mock import Mock

from fastapi.testclient import TestClient
from sqlalchemy import event

from app.foodstuffs.models.embedding import FoodstuffEmbedding
from app.foodstuffs.models.foodstuff import Foodstuff
from app.foodstuffs.services.embeddings import source_text
from app.foodstuffs.services.search import FoodstuffSemanticSearch
from app.identity.schemas.user import UserOut
from app.infrastructure.database.session import SessionLocal, engine
from app.infrastructure.embeddings.config import PROFILE, STORAGE_DIMENSIONS
from app.infrastructure.embeddings.embeddings import EmbeddingClient
from tests.foodstuffs.helpers import create_foodstuff


def test_semantic_search_batches_foodstuff_nutrients(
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
    with SessionLocal.begin() as session:
        for food in foods:
            item = session.get_one(Foodstuff, food["id"])
            row = next(row for row in item.nutrients if row.nutrient == "kcal")

            row.source_url = "https://example.test/label"
            row.source_consulted_on = date(2024, 1, 1)
            row.source_category = "manufacturer"
            row.is_estimate = False
            session.add(
                FoodstuffEmbedding(
                    foodstuff_id=item.id,
                    profile=PROFILE,
                    source_text=source_text(item),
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
        food_search = FoodstuffSemanticSearch(
            SessionLocal, embeddings, owner_id=signed_in_user.id
        )
        for limit in (1, 3):
            statements.clear()
            matches = food_search.search("food", limit)
            assert len(matches) == limit
            assert matches[0].foodstuff.kcal is not None
            assert matches[0].foodstuff.protein == Decimal(0)
            assert matches[0].foodstuff.fiber is None
            assert 0 < len(statements) <= 1
    finally:
        event.remove(engine, "before_cursor_execute", record)
