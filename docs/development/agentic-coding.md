# Agentic coding

| Resource | Purpose |
| --- | --- |
| [AGENTS.md](../../AGENTS.md) | Repository rules for coding agents, including approval boundaries and required validation. |
| [Skills](../../.agents/skills/) | Repository workflows and technology guidance. |
| [Hooks](../../.codex/hooks.json) | Codex prompt and stop hooks for frontend and backend app and tooling validation. |
| [Codex configuration](../../.codex/config.toml) | Project MCP connections for Angular CLI, OpenAI documentation, and Playwright tests. |

- Use [`concept-creator`](../../.agents/skills/concept-creator/SKILL.md) when exploring an idea.
- Use [`orchestrate-iteration`](../../.agents/skills/orchestrate-iteration/SKILL.md) for scoped implementation and verification.
- Explicitly request [`orchestrate-delivery`](../../.agents/skills/orchestrate-delivery/SKILL.md) for spec-driven delivery with milestone reviews.

Review and trust hooks in Codex before relying on them. Prepare the [validation prerequisites](validation.md#test-prerequisites). Hook logs are under `.codex-validation/` at the repository root. Update absolute paths in [.codex/hooks.json](../../.codex/hooks.json) when relocating the checkout.

Use `/skills` and `/hooks` to inspect them in the Codex CLI; see the [official command reference](https://learn.chatgpt.com/docs/developer-commands).
