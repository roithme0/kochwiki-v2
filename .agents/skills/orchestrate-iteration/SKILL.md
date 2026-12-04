---
name: orchestrate-iteration
description: Implement and verify changes in a single-agent workflow. Use by default for implementation requests unless the user explicitly selects another workflow or implementation skill.
---

# Orchestrate Iteration

Handle the request yourself from implementation through verification and documentation. Use the request as the brief and work without separate specs, milestone plans, or sub-agents.

- **Implementation.** Make a clean change at the boundary that owns the behavior. Follow existing patterns where they fit and refactor locally when needed to keep the code coherent. Keep the scope tied to the request.
- **Tests.** Adapt existing tests when the intended behavior changes and preserve relevant regression coverage. Follow the [shared test design guidance](../../references/test-design.md) when editing tests. Run relevant existing checks. Do not add test cases.
- **Documentation.** Follow the [docs skill](../docs/SKILL.md) when the change affects maintained documentation. Make those updates yourself.
- **Closeout.** Summarize the change, verification results, and any material coverage gap.

If the change needs new regression tests, including when the repository requires them, or requires coordination beyond this workflow, explain why and ask whether to switch to [orchestrate-delivery](../orchestrate-delivery/SKILL.md).
