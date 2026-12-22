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

Install the [shared validation runner](validation.md#combined-validation) and prepare the [test prerequisites](validation.md#test-prerequisites) before relying on the Codex hooks.

Use `/skills` and `/hooks` to inspect them in the Codex CLI; see the [official command reference](https://learn.chatgpt.com/docs/developer-commands).
