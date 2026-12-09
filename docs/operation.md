# Operation

## Deployment layout

| Environment | Compose override | Application image channel |
| --- | --- | --- |
| Production | [docker-compose-production.yml](../deployment/docker-compose-production.yml) | `latest` |
| Staging | [docker-compose-staging.yml](../deployment/docker-compose-staging.yml) | `alpha` |

Load the [common Compose file](../deployment/docker-compose-common.yml) first, then the environment override. Use a separate deployment directory and `.env` per environment. Both environments bind the same relative database and storage paths, so sharing a directory would also share their data.

The gateway defaults to host port `8000`. Set `GATEWAY_PORT` in each environment's `.env` to use a different port. Environments running on the same host need distinct ports.

The [publishing workflow](../.github/workflows/publish-app.yml) publishes versioned images and updates the channel on release tags: `vX.Y.Z` → `latest`, `vX.Y.Z-alpha.N` → `alpha`. It does not deploy them to a host.

## Shared configuration

Use these settings in `deployment/.env` for both local and deployed stacks. Start with [the example file](../deployment/.env.example).

- Set `APP_DB_PASSWORD` and `POSTGRES_PASSWORD`.
- Set `GARAGE_RPC_SECRET`, `GARAGE_ADMIN_TOKEN`, and `GARAGE_SECRET_ACCESS_KEY` to 64 hexadecimal characters each. Use `GK` followed by 32 hexadecimal characters for `GARAGE_ACCESS_KEY_ID`.

### Login

- Set `OIDC_ISSUER`, `OIDC_CLIENT_ID`, and `OIDC_CLIENT_SECRET` to match the external identity provider. The client secret requires at least 32 characters without whitespace. If the backend container needs a different address for the same provider, set `OIDC_BACKCHANNEL_URL`.
- Set `OIDC_CALLBACK_URL` to the application origin plus `/api/auth/callback` and register that URL with the provider. In the identity-provider deployment, include the same origin plus `/signed-out` in `KOCHWIKI_LOGOUT_REDIRECT_URIS` and apply its client configuration. Logout ends the browser's Keycloak SSO session before redirecting, which can affect other applications sharing the session.
- The callback origin is trusted for authenticated changes. If you also make changes from another frontend origin, add it to `CSRF_TRUSTED_ORIGINS` as an exact HTTP(S) origin. Separate multiple origins with commas. Login and logout still return to the callback origin.

### Optional AI integration

Set `AI_GATEWAY_URL` to the HTTP(S) origin of the external AI service, reachable from both the gateway and backend containers. The gateway forwards AI conversations and transcription requests. The backend requests embeddings for semantic search and embedding refresh. Clearing the setting disables these features in the stack. Configure AI provider credentials in the AI service.

If the AI service calls Kochwiki's MCP server, configure `MCP_ALLOWED_HOSTS` for the hosts it uses to reach Kochwiki.

## Configure the host

- Install Docker with Compose v2 and retain the `deployment/` directory structure, including gateway, Garage, and PostgreSQL configuration.
- Put HTTPS termination in front of the HTTP gateway and set `STORAGE_PUBLIC_ORIGIN` to the public HTTPS application origin. Use that origin in the [login configuration](#login).
- Staging defaults `OIDC_ALLOW_INSECURE_HTTP` to `true`. Set it to `false` when HTTPS is configured.

## Deploy or update

Commands below run from **deployment/** and show production. For staging, use `docker-compose-staging.yml` as the second file.

Before updating, record the running image IDs, review migrations, and take a restorable backup. Channel tags move; use matching version tags or image digests for frontend and backend when a deployment must be reproducible.

```sh
docker compose --env-file .env -f docker-compose-common.yml -f docker-compose-production.yml pull
docker compose --env-file .env -f docker-compose-common.yml -f docker-compose-production.yml up -d
docker compose --env-file .env -f docker-compose-common.yml -f docker-compose-production.yml ps -a
docker compose --env-file .env -f docker-compose-common.yml -f docker-compose-production.yml logs --tail=100 backend gateway file-storage-init
```

The backend runs `alembic upgrade head` before starting. Garage initialization creates/configures image buckets; its container should exit successfully. PostgreSQL initialization runs only for a new data directory: changing passwords in `.env` does not rotate existing database credentials.

After deployment, check login, recipe loading, and image upload/download through the public origin. Check an AI conversation if configured. `/api/meta/version` reports the backend version; it is not a readiness check. Database and storage health checks do not establish that the complete application works.

## Persistent data and recovery

Paths are relative to **deployment/**:

| Data | Location |
| --- | --- |
| PostgreSQL records, sessions, image metadata, and embeddings | `postgres/data/` |
| Garage image objects and storage metadata | `garage/data/` and `garage/meta/` |
| Credentials and deployment configuration | `.env` and the configuration files used for that deployment |

Back up database and object storage together so database image references match the stored objects. For a filesystem backup, stop the stack from **deployment/**:

```sh
docker compose --env-file .env -f docker-compose-common.yml -f docker-compose-production.yml stop
```

Use the staging override when backing up staging. Back up all three data directories and configuration using the host's backup tooling. Protect copied credentials and restart with the deployment command above.

The repository has no automated backup or restore workflow. Verify recovery in an isolated deployment using a matched backup and its compatible application version before relying on it. Reverting application images alone does not reverse migrations. Unsaved proposals are held in backend memory and are lost on restart.

Session records contain ID tokens with identity claims; restrict database and backup access. Exclude logout URLs containing `id_token_hint` from logs.

## Troubleshooting

| Symptom | Start here |
| --- | --- |
| Backend does not start | Backend migration logs, database health, and database credentials. |
| Images fail | `file-storage-init` exit status, Garage health, storage credentials, and `STORAGE_PUBLIC_ORIGIN`. |
| Login fails | Provider availability, registered callback, client credentials, and backchannel connectivity. |
| AI requests fail | `AI_GATEWAY_URL` and external service connectivity; an empty URL disables the direct AI gateway route with 503. |
| Semantic search is unavailable | `AI_GATEWAY_URL`, connectivity from the backend, and AI service embedding logs. |

Use Compose logs for diagnosis.

## Monitoring

Configure metrics export in `deployment/.env`.

- Set `OTEL_EXPORTER_OTLP_METRICS_ENDPOINT` to the full HTTP(S) URL ending in `/otlp/v1/metrics`, reachable from the backend container. Leave it blank to disable export.
- Set `OTEL_METRICS_BEARER_TOKEN` to the raw token configured on the observability stack.
- Set `DEPLOYMENT_ENVIRONMENT_NAME` only if you need to override the default local label, `local`. The staging and production Compose files set their own labels.

Load the dashboard JSON files using the observability stack’s provisioning guide. [Grafana provisioning](https://github.com/roithme0/observability#provision-grafana-dashboards)

In Grafana, select the environment and time range.

If expected traffic is missing, check the backend startup logs for the metrics export status. To verify export, send requests to a matched API route across two one-minute export cycles.

### Endpoint monitoring

- [KochWiki Request Duration](../deployment/grafana/kochwiki-request-duration.json)
- [KochWiki Request Errors](../deployment/grafana/kochwiki-request-errors.json)

Use the matched-route filter to narrow the endpoint rankings.

- In **Request Duration**, use **Average request duration by endpoint** to find slow endpoints. Check **Estimated requests** to see how much traffic each average represents.
- In **Request Errors**, hover over the marker in **Errors** to see counts by status code.

### PostgreSQL monitoring

- Compare connection acquisition time with query execution time. Check the execution count when interpreting a query pattern’s average. [KochWiki PostgreSQL Performance](../deployment/grafana/kochwiki-postgresql-performance.json)
- Check for pool exhaustion when acquisition fails. The query failure rate includes timeouts and disconnects. Constraint violations count toward executions only. [KochWiki PostgreSQL Errors](../deployment/grafana/kochwiki-postgresql-errors.json)

**No attempts** means the selected range contains no observed connection acquisitions. PostgreSQL availability is unknown during idle periods. Counts use export timestamps, so activity near a time boundary can appear in an adjacent range. Counts can be overstated when reporting resumes after a long gap.
