# Validation

Run commands from the **repository root** unless a different directory is specified. See the [development prerequisites](general.md#prerequisites) for tool versions.

## Formatting and linting only

Run either command on its own or run formatting before linting. Formatting updates changed files in place. Review the diff afterward.

| Scope | Format changed files | Lint |
| --- | --- | --- |
| Frontend, from `frontend/` after `npm ci` | `npm run format:changed` | `npm run lint` |
| Backend, from the repository root with [backend development dependencies](general.md#update-the-api-contract) installed | `node .agents/validation/backend.mts --format` | `node .agents/validation/backend.mts --lint` |

## Tests only

List groups with `node .agents/validation/test.mts --list`. To filter by file or case, select one concrete group and pass its runner arguments after `--`. Without a filter, each selected group runs in full.

```sh
node .agents/validation/test.mts --group frontend-app -- --include 'src/**/example.component.spec.ts'
node .agents/validation/test.mts --group backend -- tests/path/test_example.py::test_case
node --test .agents/validation/shared.test.mts
```

Install the [test prerequisites](#test-prerequisites). For browser component tests, use `frontend-browser` with the same `--include` flag. See [end-to-end tests](end-to-end-tests.md) for isolated E2E setup and filters.

## Test prerequisites

Install frontend dependencies and Chromium from `frontend/`:

```sh
npm ci
npx playwright install chromium
```

Install [backend development dependencies](general.md#update-the-api-contract). Pytest fixtures require a dedicated PostgreSQL database, which they migrate and clear. Start it from the repository root:

```sh
docker compose -f deployment/tests/docker-compose-test.yml up -d --wait db
```

The default database URL is `postgresql+psycopg://test:test@localhost:5433/kochwiki_test`. Set `TEST_DATABASE_URL` to use another dedicated test database.

## Combined validation

The [validation configuration](../../validation.toml) defines the checks available to the Python runner. Install the [test prerequisites](#test-prerequisites) before running all non-E2E checks.

```sh
python -B scripts/validation/validate.py --list
python -B scripts/validation/validate.py --groups format lint contract backend frontend
```

Omit `format` to run the same checks as CI. Select individual commands with `phase:name`, such as `lint:eslint` or `frontend:app`. The `backend:tooling` command runs the shared test groups for validation and app tooling. Use the [test-only commands](#tests-only) to filter by file or case and the [E2E guide](end-to-end-tests.md) for a local isolated run. CI selects `e2e:prebuilt` after the non-E2E checks and image build succeed.

The [Codex hooks](../../.codex/hooks.json) record the worktree at prompt submission and run the non-E2E checks with formatting at Stop if the Git-visible state changes. Formatting considers staged, unstaged, and non-ignored untracked files across the worktree. Review hook definitions in Codex with `/hooks`.
