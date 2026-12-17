# Agents Guide

## AI Workflow

- No destructive commands.
- Never commit API keys or tokens.
- Use `.env` files for local secrets.
- If a user message is phrased as a question, answer it in chat first and ask for explicit confirmation before making code or file changes.
- Summarize changes and call out risks.

## Communication Preferences

- Keep responses concise.
- Be critical; Be a collaborator; point out potential issues and missed details.
- Ask clarifying questions when necessary.
- Clearly communicate uncertainties; minimize false statements.

## Validation

After edits, run applicable formatting and lint checks, then run only tests that directly cover this turn's changes. Skip tests if none are relevant. Select specific test files or cases. Leave full test groups and the full non-E2E suite to the Codex Stop hook unless the user requests a broader run. See [validation commands and prerequisites](docs/development/validation.md).

- For manual formatting, limit changes to in-scope staged, unstaged, and untracked files. Respect exclusions, leave the Git index unchanged, coordinate before formatting unrelated user edits, and review the diff. Full-backend formatting requires an explicit request.
- Treat lint warnings as failures. Use `lint:fix` deliberately and review its diff.
- Run the relevant [isolated E2E tests](docs/development/end-to-end-tests.md) for changes to browser flows, frontend/backend integration, or deployment behavior.
- Review and trust the [Codex hooks](.codex/hooks.json) before relying on them. If the Git-visible worktree changed during the turn, the Stop hook runs the [configured non-E2E checks](validation.toml), including formatters that consider eligible staged, unstaged, and non-ignored untracked files across the worktree. They may also format edits outside the current task.
- Fix findings introduced by your work and get authorization for broader cleanup. Report incomplete validation and its cause.
