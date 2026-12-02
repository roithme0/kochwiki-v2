from collections.abc import Iterator
from contextlib import ExitStack, contextmanager
from uuid import UUID

from app.foodstuffs.services.embeddings import (
    FoodstuffEmbeddingService,
)
from app.foodstuffs.services.embeddings import (
    foodstuff_refresh as foodstuff_refresh_coordinator,
)
from app.foodstuffs.services.search import FoodstuffSemanticSearch
from app.infrastructure.database.session import SessionLocal
from app.infrastructure.embeddings.config import EmbeddingSettings
from app.infrastructure.embeddings.embeddings import EmbeddingClient
from app.infrastructure.embeddings.refresh import EmbeddingRefreshWorker
from app.infrastructure.mcp.services import MCPServices
from app.recipes.services.embeddings import (
    RecipeEmbeddingService,
)
from app.recipes.services.embeddings import (
    recipe_refresh as recipe_refresh_coordinator,
)
from app.recipes.services.search import RecipeSemanticSearch


@contextmanager
def semantic_search_services(
    settings: EmbeddingSettings, services: MCPServices
) -> Iterator[EmbeddingClient]:
    with ExitStack() as cleanup:
        embeddings = EmbeddingClient.from_settings(settings)
        cleanup.callback(embeddings.close)
        services.bind_foodstuff_search(
            lambda owner_id: FoodstuffSemanticSearch(
                SessionLocal, embeddings, owner_id=owner_id
            )
        )
        cleanup.callback(services.bind_foodstuff_search, None)
        services.bind_recipe_search(RecipeSemanticSearch(SessionLocal, embeddings))
        cleanup.callback(services.bind_recipe_search, None)
        yield embeddings


@contextmanager
def embedding_refresh_workers(embeddings: EmbeddingClient) -> Iterator[None]:
    with ExitStack() as cleanup:
        if embeddings.available:
            foodstuff_refresh_service = FoodstuffEmbeddingService(
                SessionLocal, embeddings
            )
            foodstuff_worker: EmbeddingRefreshWorker[int] = EmbeddingRefreshWorker(
                foodstuff_refresh_service.refresh_one,
                lambda: foodstuff_refresh_service.refresh_all(
                    foodstuff_worker.is_stopping
                ),
                coordinator=foodstuff_refresh_coordinator,
            )
            cleanup.callback(foodstuff_worker.stop)
            foodstuff_worker.start()

            recipe_refresh_service = RecipeEmbeddingService(SessionLocal, embeddings)
            recipe_worker: EmbeddingRefreshWorker[UUID] = EmbeddingRefreshWorker(
                recipe_refresh_service.refresh_one,
                lambda: recipe_refresh_service.refresh_all(recipe_worker.is_stopping),
                coordinator=recipe_refresh_coordinator,
            )
            cleanup.callback(recipe_worker.stop)
            recipe_worker.start()
        yield
