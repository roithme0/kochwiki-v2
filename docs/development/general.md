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

1. Copy [deployment/.env.example](../../deployment/.env.example) to `deployment/.env` and set `GATEWAY_PORT=8002` to match the frontend development proxy. Follow the [shared configuration](../operation.md#shared-configuration) to set database and Garage credentials.
2. The UI requires login through an external identity provider. Use `http://localhost:8002` as the application origin for the container UI, or `http://localhost:4202` for frontend live reload. See the [login configuration](../operation.md#login).
3. If you have an AI service, set `AI_GATEWAY_URL` to an origin reachable from Docker, such as `http://host.docker.internal:8000`. Otherwise, clear the example value. See the [AI integration settings](../operation.md#optional-ai-integration).

4. From the **repository root**:

   ```sh
   docker compose --env-file deployment/.env -f deployment/docker-compose-common.yml -f deployment/docker-compose-local.yml up --build -d
   ```

Open `http://localhost:8002` for the container UI. Database migrations run when the backend starts.

### Frontend live reload

Keep the local stack running. From **frontend/**:

```sh
npm ci
npm start
```

Open `http://localhost:4202`. API and storage requests proxy to port 8002. Configure login for port 4202 as described above so it returns to the dev server. For AI conversations, copy [frontend/.env.example](../../frontend/.env.example) to `frontend/.env` and set `AI_GATEWAY_URL` to the service origin reachable from the host. Backend embeddings still use `deployment/.env`.

### Backend changes and debugging

The container has no live reload. From the **repository root**, rebuild after backend edits:

```sh
docker compose --env-file deployment/.env -f deployment/docker-compose-common.yml -f deployment/docker-compose-local.yml up --build -d backend
docker compose --env-file deployment/.env -f deployment/docker-compose-common.yml -f deployment/docker-compose-local.yml logs -f backend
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
