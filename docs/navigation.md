# Repository navigation

Kochwiki manages foodstuffs, versioned recipes, nutrition, and images, with an AI conversation for improving recipes.

## System overview

```mermaid
flowchart LR
    Browser --> Gateway[NGINX gateway]
    Gateway -->|pages| Frontend[Angular frontend]
    Gateway -->|/api/ and /mcp/| Backend[FastAPI backend]
    Gateway -->|/storage/| Storage[Garage object storage]
    Gateway -->|/ai/| AI[External AI service]
    AI -->|MCP tools| Backend
    Backend --> Database[PostgreSQL + pgvector]
    Backend --> Storage
    Backend --> Identity[External OIDC identity provider]
    Backend -->|embeddings| AI
```

Start with the [gateway configuration](../deployments/gateway/nginx.conf) for browser routes and the [embedding client](../backend/app/infrastructure/embeddings/embeddings.py) for backend AI requests. To connect the AI service and identity provider, see [shared configuration](operation.md#shared-configuration).

## Code map

| Area | Responsibilities and starting points |
| --- | --- |
| [Frontend](../frontend/src/app/) | Pages, UI state, and HTTP calls. Start with [routes](../frontend/src/app/app.routes.ts); feature code lives under `recipes/` and `foodstuffs/`, shared UI and session handling under `core/`. |
| [Backend](../backend/app/) | Start with [application assembly](../backend/app/main.py) and the [HTTP router](../backend/app/api/router.py). `recipes/` and `foodstuffs/` contain routes, schemas, services, and database models. |
| [Identity](../backend/app/identity/) | OIDC login, application sessions, and users. Frontend session state starts in [ActiveUserService](../frontend/src/app/core/services/active-user.service.ts). |
| [Images](../backend/app/images/) | Shared image metadata, transfers, and [upload lifecycle and ownership](../backend/app/images/uploads.py); recipe and foodstuff routes associate images with their records. |
| [Infrastructure](../backend/app/infrastructure/) | Database sessions, object storage adapters, embedding refresh and semantic search, and [MCP tool registration](../backend/app/infrastructure/mcp/server.py). |
| [Deployment](../deployments/) | Environment-specific Compose definitions, gateway routing, and storage/database initialization. [Publishing workflow](../.github/workflows/publish-app.yml) builds and publishes application images. |

Database changes live in [Alembic migrations](../backend/alembic/versions/). Backend schemas produce the [generated frontend contract](../frontend/src/app/core/api/generated/) through the [contract generator](../frontend/scripts/kochwiki-contract.mjs).

## Follow a flow

- **Read or edit a recipe:** [recipe page](../frontend/src/app/recipes/pages/recipe-page/recipe-page.component.ts) → [frontend API service](../frontend/src/app/recipes/services/recipe-backend.service.ts) → [HTTP routes](../backend/app/recipes/routes/recipes.py) → [recipe service](../backend/app/recipes/services/recipes.py) → [database models](../backend/app/recipes/models/recipe.py).
- **Improve a recipe:** The [conversation page](../frontend/src/app/recipes/pages/recipe-conversation-page/recipe-conversation-page.component.ts) uses ChatUI through `/ai/`. The AI service stores conversations and calls Kochwiki's MCP tools for [recipe proposals](../backend/app/infrastructure/mcp/recipes.py) and [foodstuff catalogue operations](../backend/app/infrastructure/mcp/foodstuffs.py). See the [recipe lifecycle](domains/recipes.md#version-lifecycle) for when a proposal becomes a saved draft.
- **MCP identity:** Browser operations use authenticated sessions. MCP discovery and recipe reads are public. MCP tools for proposals and personal catalogue actions identify the user through the unverified [`X-Application-User` assertion](../backend/app/infrastructure/mcp/asserted_identity.py).
- **Upload an image:** [frontend transfer service](../frontend/src/app/core/services/image-transfer.service.ts) requests upload instructions, sends the file through `/storage/`, then asks the backend to complete the upload. [Image transfers](../backend/app/images/transfers.py) validate the file and persist image metadata.
- **Display an image:** Recipe and foodstuff images use stable `/api/recipe-images/{id}/content` and `/api/foodstuff-images/{id}/content` URLs. On a cache miss the backend authenticates and signs access; the gateway retrieves bytes from private storage. Successful responses permit private immutable browser caching for one year, so cached images can remain available after logout or deletion. Replacing an image creates a new ID and URL.

## Find related tests

- Frontend: `*.spec.ts` files beside the implementation; script tests in [frontend/scripts/](../frontend/scripts/).
- Backend: [backend/tests/](../backend/tests/), grouped by feature and infrastructure area.
- Browser E2E: [frontend/e2e/](../frontend/e2e/), real-login navigation against the [isolated stack](../deployments/tests/docker-compose-e2e.yml); run instructions in the [E2E guide](development/end-to-end-tests.md).
- Shared validation: [configuration](../validation.toml), [runner dependency](../requirements-validation.txt), and [repository check helpers](../.agents/validation/).
- Deployment integrations: [deployments/tests/](../deployments/tests/), including gateway and storage checks.
