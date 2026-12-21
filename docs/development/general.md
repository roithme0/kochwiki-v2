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
2. Copy [deployment/.env.example](../../deployment/.env.example) to `deployment/.env`. Set database and Garage credentials, the OIDC client secret, and the CA bundle path. See the [shared configuration](../operation.md#shared-configuration).
3. If you run the AI Service, the two gateways communicate over the shared gateway network. If you develop without it, set `AI_SERVICE_GATEWAY_URL` empty. See the [AI integration settings](../operation.md#optional-ai-integration).

4. From the **repository root**:

   ```sh
   docker compose --env-file deployment/.env -f deployment/docker-compose-common.yml -f deployment/docker-compose-local.yml up --build -d
   ```

Open `https://kochwiki.home.arpa:4433` or the KochWiki URL configured in Caddy. Database migrations run when the backend starts.

### Frontend live reload

Keep the local stack running. Copy [frontend/.env.example](../../frontend/.env.example) to `frontend/.env` and adjust the gateway URLs if you use different names or ports. Set `NODE_EXTRA_CA_CERTS` in your shell to the absolute path to Caddy's public `root.crt` before starting Node. From **frontend/**:

```sh
npm ci
npm start
```

Open `http://localhost:4202`. API and storage requests go through Caddy. To use login and logout with live reload, set `OIDC_CALLBACK_URL=http://localhost:4202/api/auth/callback` in `deployment/.env` and register that callback and `http://localhost:4202/signed-out` in Keycloak. KochWiki trusts the callback origin for authenticated changes. If you also make authenticated requests from the Caddy-served frontend during live reload, add its HTTPS origin to `CSRF_TRUSTED_ORIGINS`. Keep the issuer and storage origin on HTTPS. Frontend AI requests use `frontend/.env`, while backend embeddings use `deployment/.env`.

### Backend changes and debugging

The container has no live reload. From the **repository root**, rebuild after backend edits:

```sh
docker compose --env-file deployment/.env -f deployment/docker-compose-common.yml -f deployment/docker-compose-local.yml up --build -d backend
docker compose --env-file deployment/.env -f deployment/docker-compose-common.yml -f deployment/docker-compose-local.yml restart gateway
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
