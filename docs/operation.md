# Operation

## Deployment layout

| Environment | Compose overlay | Application image channel |
| --- | --- | --- |
| Production | [docker-compose-production.yml](../deployments/docker-compose-production.yml) | `latest` |
| Staging | [docker-compose-staging.yml](../deployments/docker-compose-staging.yml) | `alpha` |

Keep a separate host deployment directory and `.env` for each environment. Both environments use the same relative database and storage paths.

Start Certificate Gateway and Identity Provider separately. KochWiki's Nginx gateway joins the shared network as `kochwiki-gateway` and publishes no host port. The local, staging, and production overlays use `certificate-gateway-local`, `certificate-gateway-staging`, and `certificate-gateway-production` respectively. Start the matching Certificate Gateway environment before KochWiki so the external network exists. If you set `CERTIFICATE_GATEWAY_NETWORK`, use the same value in both deployments.

The [publishing workflow](../.github/workflows/publish-app.yml) publishes versioned images and updates the channel on release tags: `vX.Y.Z` → `latest`, `vX.Y.Z-alpha.N` → `alpha`. It does not deploy them to a host.

## Shared configuration

Use these settings in `deployments/.env` locally and in `.env` at the root of each host deployment directory. Start with [the example file](../deployments/.env.example).

- Set `APP_DB_PASSWORD` and `POSTGRES_PASSWORD`.
- Set `GARAGE_RPC_SECRET`, `GARAGE_ADMIN_TOKEN`, and `GARAGE_SECRET_ACCESS_KEY` to 64 hexadecimal characters each. Use `GK` followed by 32 hexadecimal characters for `GARAGE_ACCESS_KEY_ID`.

### Certificate Gateway root

Deploy the matching Certificate Gateway first. Copy its public `root.crt` from `/data/caddy/pki/authorities/local/root.crt` in the gateway container, following the [Certificate Gateway instructions](https://github.com/roithme0/certificate-gateway#readme). Save it as `certificate-gateway-root.crt` in the KochWiki deployment directory and set `CERTIFICATE_GATEWAY_CA_FILE` to that file. If it previously pointed to `backend-ca-bundle.crt`, update it to point to the public root. KochWiki mounts the certificate read-only and adds it to the default trust stores of the backend and Nginx at startup.

Copy the root once per environment. Routine server certificate renewal keeps the same root. If you rotate the root or lose Caddy's persisted data and it creates a new one, copy the new root and recreate the KochWiki backend and gateway containers.

### Login

- Set `OIDC_ISSUER`, `OIDC_CLIENT_ID`, and `OIDC_CLIENT_SECRET` to match the Identity Provider. The backend and browser use the same HTTPS issuer URL. The client secret requires at least 32 characters without whitespace.
- Set `OIDC_CALLBACK_URL` to the application origin plus `/api/auth/callback` and register that URL with the provider. In the identity-provider deployment, include the same origin plus `/signed-out` in `KOCHWIKI_LOGOUT_REDIRECT_URIS` and apply its client configuration. Logout ends the browser's Keycloak SSO session before redirecting, which can affect other applications sharing the session.
- The callback origin is trusted for authenticated changes. If you also make changes from another frontend origin, add it to `CSRF_TRUSTED_ORIGINS` as an exact HTTP(S) origin. Separate multiple origins with commas. Login and logout still return to the callback origin.
- Set `IDENTITY_PROVIDER_HOST`, `OBSERVABILITY_HOST`, and `GATEWAY_HTTPS_PORT` to match the certificate gateway. The KochWiki gateway forwards connections to these names from its private network to Caddy while the backend validates the HTTPS certificates.

### Optional AI integration

Set `AI_SERVICE_GATEWAY_URL` to `http://ai-service-gateway` to use the AI Service gateway on the shared gateway network. The KochWiki gateway forwards conversations, transcription, and backend embeddings to that address. Clear `AI_SERVICE_GATEWAY_URL` to disable those features. Configure AI provider credentials in the AI Service.

The AI Service gateway calls KochWiki MCP at `http://kochwiki-gateway/mcp/`. The deployment adds that Docker alias to the allowed hosts. Use `MCP_ALLOWED_HOSTS` for any additional hosts.

## Prepare the rollout file

From the repository's **deployments/** directory, render the target overlay over the [common Compose file](../deployments/docker-compose-common.yml). Use a Compose version supporting all three flags below. Clear unintended `COMPOSE_PROJECT_NAME` overrides from the shell and source dotenv inputs so the overlay supplies the project name.

```sh
# Staging (project kochwiki-v2-staging)
docker compose -f docker-compose-common.yml -f docker-compose-staging.yml config --no-interpolate --no-path-resolution --no-env-resolution > compose.staging.yml

# Production (project kochwiki-v2-production)
docker compose -f docker-compose-common.yml -f docker-compose-production.yml config --no-interpolate --no-path-resolution --no-env-resolution > compose.production.yml
```

Transfer the output only after the render succeeds. The flags preserve host substitutions and relative paths. Keep PostgreSQL healthcheck shell escapes verbatim. Keep real credentials in the host's `.env`. Before rollout, compare the resolved layered configuration against the generated file using identical test environment values and the same project directory.

## Configure the host

Place the generated file at the root of the matching environment's existing deployment directory, alongside its `.env`, and name it `compose.rollout.yml`. Copy the following configuration files from the repository's **deployments/** directory into the same relative paths on the host.

- `gateway/nginx.conf` and `gateway/configure-ai-gateway.sh`
- `garage/garage.toml`, `garage/init_storage.py`, and `garage/buckets.json`
- `postgres/init-kochwiki.sh`

Preserve permissions and the existing `postgres/data/`, `garage/data/`, and `garage/meta/` directories. Keep the matching Caddy public root at the host path configured by `CERTIFICATE_GATEWAY_CA_FILE`. Set `STORAGE_PUBLIC_ORIGIN` to KochWiki's external HTTPS origin in Caddy and use that origin in the [login configuration](#login).

## Deploy or update

Run the following commands from the target environment's host deployment directory.

For the root-only rollout, publish the revised backend image to the environment's channel before pulling. Its startup installs the mounted root before database migrations run.

Before updating, record the running image IDs, review migrations, and take a restorable backup. Channel tags move; use matching version tags or image digests for frontend and backend when a deployment must be reproducible.

```sh
docker compose --env-file .env -f compose.rollout.yml config --quiet
docker compose --env-file .env -f compose.rollout.yml pull
docker compose --env-file .env -f compose.rollout.yml up -d
docker compose --env-file .env -f compose.rollout.yml ps -a
docker compose --env-file .env -f compose.rollout.yml logs --tail=100 backend gateway file-storage-init
```

The backend runs `alembic upgrade head` before starting. Garage initialization creates/configures image buckets; its container should exit successfully. PostgreSQL initialization runs only for a new data directory: changing passwords in `.env` does not rotate existing database credentials.

After deployment, check OIDC discovery and sign-in, recipe loading, and image upload and download through the public origin. If AI integration is configured, check a conversation and the AI Service's access to KochWiki MCP. `/api/meta/version` reports the backend version; it is not a readiness check. Database and storage health checks do not establish that the complete application works.

## Persistent data and recovery

Paths are relative to the environment's host deployment directory.

| Data | Location |
| --- | --- |
| PostgreSQL records, sessions, image metadata, and embeddings | `postgres/data/` |
| Garage image objects and storage metadata | `garage/data/` and `garage/meta/` |
| Credentials and deployment configuration | `.env` and the configuration files used for that deployment |

Back up database and object storage together so database image references match the stored objects. For a filesystem backup, stop the stack from the target environment's host deployment directory.

```sh
docker compose --env-file .env -f compose.rollout.yml stop
```

Back up all three data directories and configuration using the host's backup tooling. Protect copied credentials and restart with the deployment command above.

The repository has no automated backup or restore workflow. Verify recovery in an isolated deployment using a matched backup and its compatible application version before relying on it. Reverting application images alone does not reverse migrations. Unsaved proposals are held in backend memory and are lost on restart.

Session records contain ID tokens with identity claims; restrict database and backup access. Exclude logout URLs containing `id_token_hint` from logs.

## Troubleshooting

| Symptom | Start here |
| --- | --- |
| Backend does not start | Backend migration logs, database health, and database credentials. |
| Images fail | `file-storage-init` exit status, Garage health, storage credentials, and `STORAGE_PUBLIC_ORIGIN`. |
| Login fails | HTTPS issuer URL and CA trust in the backend, registered callback, and client credentials. |
| AI requests fail | `AI_SERVICE_GATEWAY_URL` and external service connectivity; an empty URL disables the direct AI gateway route with 503. |
| Semantic search is unavailable | `AI_SERVICE_GATEWAY_URL`, connectivity from the backend, and AI service embedding logs. |

Use Compose logs for diagnosis.

## Monitoring

Configure metrics export in the same `.env` used for deployment.

- Set `OTEL_EXPORTER_OTLP_METRICS_ENDPOINT` to the full HTTP(S) URL ending in `/otlp/v1/metrics`, reachable from the backend container. Leave it blank to disable export.
- Set `OTEL_METRICS_BEARER_TOKEN` to the raw token configured on the observability stack.
- Set `DEPLOYMENT_ENVIRONMENT_NAME` only if you need to override the default local label, `local`. The staging and production Compose files set their own labels.

Load the dashboard JSON files using the observability stack’s provisioning guide. [Grafana provisioning](https://github.com/roithme0/observability#provision-grafana-dashboards)

In Grafana, select the environment and time range.

If expected traffic is missing, check the backend startup logs for the metrics export status. To verify export, send requests to a matched API route across two one-minute export cycles.

### Endpoint monitoring

- [KochWiki Request Duration](../deployments/grafana/kochwiki-request-duration.json)
- [KochWiki Request Errors](../deployments/grafana/kochwiki-request-errors.json)

Use the matched-route filter to narrow the endpoint rankings.

- In **Request Duration**, use **Average request duration by endpoint** to find slow endpoints. Check **Estimated requests** to see how much traffic each average represents.
- In **Request Errors**, hover over the marker in **Errors** to see counts by status code.

### PostgreSQL monitoring

- Compare connection acquisition time with query execution time. Check the execution count when interpreting a query pattern’s average. [KochWiki PostgreSQL Performance](../deployments/grafana/kochwiki-postgresql-performance.json)
- Check for pool exhaustion when acquisition fails. The query failure rate includes timeouts and disconnects. Constraint violations count toward executions only. [KochWiki PostgreSQL Errors](../deployments/grafana/kochwiki-postgresql-errors.json)

**No attempts** means the selected range contains no observed connection acquisitions. PostgreSQL availability is unknown during idle periods. Counts use export timestamps, so activity near a time boundary can appear in an adjacent range. Counts can be overstated when reporting resumes after a long gap.
