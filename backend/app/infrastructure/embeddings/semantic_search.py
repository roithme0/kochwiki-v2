from abc import ABC, abstractmethod
from collections.abc import Callable

from sqlalchemy.orm import Session

from app.infrastructure.embeddings.config import (
    DEFAULT_SEARCH_RESULTS,
    MAX_SEARCH_RESULTS,
    MIN_SEARCH_RESULTS,
)
from app.infrastructure.embeddings.embeddings import (
    EmbeddingClient,
    QueryEmbeddingError,
    SemanticSearchUnavailable,
)


class SemanticSearch[Candidate](ABC):
    def __init__(
        self, sessions: Callable[[], Session], embeddings: EmbeddingClient
    ) -> None:
        self.sessions = sessions
        self.embeddings = embeddings
        self.profile = embeddings.profile

    def search(
        self, query: str, limit: int = DEFAULT_SEARCH_RESULTS
    ) -> list[Candidate]:
        if not query.strip():
            raise ValueError("Query must not be blank")
        if (
            isinstance(limit, bool)
            or not isinstance(limit, int)
            or not MIN_SEARCH_RESULTS <= limit <= MAX_SEARCH_RESULTS
        ):
            raise ValueError(
                f"Result limit must be between {MIN_SEARCH_RESULTS} and {MAX_SEARCH_RESULTS}"
            )
        if not self.embeddings.available:
            raise SemanticSearchUnavailable(
                "Semantic search unavailable: AI_SERVICE_GATEWAY_URL is missing"
            )
        try:
            vector = self.embeddings.embed(query.strip(), self.profile)
        except Exception as error:  # noqa: BLE001 - isolate optional service failures
            raise QueryEmbeddingError(
                "Query embedding failed (" + type(error).__name__ + ")"
            ) from None
        return self._retrieve(vector, limit)

    @abstractmethod
    def _retrieve(self, vector: list[float], limit: int) -> list[Candidate]: ...
