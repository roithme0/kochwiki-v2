# Development

- [Validation](validation.md)
- [End-to-end tests](end-to-end-tests.md)
- [Agentic coding](agentic-coding.md)

## Prerequisites

- Docker with Compose v2; Node.js 24 and Python 3.13 for host-side development.
- GitHub Packages access to `@roithme0/chat-ui`. Set `NPM_TOKEN` in your shell for npm; put the token in the ignored `frontend/.npm-token` file for Docker builds.
- Keep local credentials in ignored files. The `.env.example` files contain placeholders to replace.

Commands below run from the stated directory. On Windows, use `npm.cmd` if PowerShell blocks `npm.ps1`.

## Run locally

1. Start Certificate Gateway and Identity Provider as separate Compose projects. Configure the local hostnames and trust Caddy's public root as described in the gateway README.
2. Copy [deployments/.env.example](../../deployments/.env.example) to `deployments/.env`. Set database, Garage, and pgAdmin credentials, the OIDC client secret, and the path to the matching Caddy public root certificate. See the [shared configuration](../operation.md#shared-configuration).
3. If you run the AI Service, the two gateways communicate over the shared gateway network. If you develop without it, set `AI_SERVICE_GATEWAY_URL` empty. See the [AI integration settings](../operation.md#optional-ai-integration).

4. From the **repository root**:

   ```sh
   docker compose --env-file deployments/.env -f deployments/docker-compose-common.yml -f deployments/docker-compose-local.yml up --build -d
   ```

Open `https://kochwiki.home.arpa:4433` or the KochWiki URL configured in Caddy. Database migrations run when the backend starts.

Local PostgreSQL data and Garage objects and metadata live in `deployments/postgres/data/pgdata/`, `deployments/garage/data/`, and `deployments/garage/meta/`. Their contents are ignored by Git. Existing installations using the former named volumes start with empty data directories after this change; migrate both the database and Garage data together before starting the updated stack if you need to retain them. The old volumes are not removed automatically.

### Inspect the local database

pgAdmin starts with the local stack. Open `http://localhost:5050` and sign in with `PGADMIN_EMAIL` and `PGADMIN_PASSWORD` from `deployments/.env`. The KochWiki server is pre-registered; connect using `APP_DB_PASSWORD` from the same file. Server definitions are imported when pgAdmin's configuration volume is first initialized, so later changes to the database name or user must also be updated in pgAdmin. The app database user can modify data.

### Frontend live reload

With the local stack running on Docker Desktop, start Angular from **frontend/** and leave it running:

```sh
npm ci
npm start -- --host 127.0.0.1
```

Set `KOCHWIKI_FRONTEND_DEV_SERVER=1` in `deployments/.env` and recreate the KochWiki gateway from the **repository root**:

```sh
docker compose --env-file deployments/.env -f deployments/docker-compose-common.yml -f deployments/docker-compose-local.yml up -d --no-deps --force-recreate gateway
```

Open `https://kochwiki.home.arpa:4433` in the Chrome instance configured for the local gateway. KochWiki's gateway forwards frontend requests and the live-reload WebSocket to Angular on port `4200`. It still handles `/api`, `/storage`, and `/ai`, so the HTTPS login and logout URLs in the regular local configuration also work during frontend development. If you use a custom KochWiki hostname, add it to the local `serve` configuration's `allowedHosts` in [frontend/angular.json](../../frontend/angular.json).

Set `KOCHWIKI_FRONTEND_DEV_SERVER=0` and rerun the gateway command to switch back to the built frontend.

### Backend changes and debugging

The container has no live reload. From the **repository root**, rebuild after backend edits:

```sh
docker compose --env-file deployments/.env -f deployments/docker-compose-common.yml -f deployments/docker-compose-local.yml up --build -d backend
docker compose --env-file deployments/.env -f deployments/docker-compose-common.yml -f deployments/docker-compose-local.yml restart gateway
docker compose --env-file deployments/.env -f deployments/docker-compose-common.yml -f deployments/docker-compose-local.yml logs -f backend
```

### Backend dependencies

Declare runtime and development dependencies in `backend/pyproject.toml`. With [uv](https://docs.astral.sh/uv/) installed, regenerate both pinned files from **backend/** after changing dependencies:

```sh
uv pip compile pyproject.toml --constraint requirements.txt --universal --no-annotate --output-file requirements.txt
uv pip compile pyproject.toml --group dev --constraint requirements.txt --universal --no-annotate --output-file requirements-dev.txt
```

Run the commands in order so development dependencies use the runtime pins. Review both generated files and commit them with the declarations.

## Update the API contract

Set up Python dependencies from **backend/**:

```sh
python -m venv .venv
```

Activate that environment (`.venv\Scripts\Activate.ps1` in PowerShell; `source .venv/bin/activate` in Bash), then run:

```sh
python -m pip install -r requirements-dev.txt
```

From **frontend/**, with npm dependencies installed:

```sh
npm run generate:kochwiki-contract
npm run check:kochwiki-contract
```

Ship backend schema changes and frontend consumers together. Review generated changes; do not edit generated files by hand. The generator uses `backend/.venv` automatically, or the interpreter selected by `PYTHON`.
