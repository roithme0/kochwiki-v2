---
name: ai-setup-sync
description: Check for and pull shared Codex setup updates from ai-setup into the current repository. Use when asked to initialize, check, or sync the repository's skills, references, sub-agents, or other shared setup files.
---

# Sync AI setup

Run in the receiving repository. Pull from ai-setup and apply approved changes to the receiving repository only. The user brings improvements back to ai-setup manually.

## 1. Pin the source and compare

- **Source.** Read the receiving repository's instructions and [sync record](#sync-record). For a routine sync, use `https://github.com/roithme0/ai-setup.git`. Ask the remote for its current default branch on every run.
- **Target commit.** Fetch the resolved branch and pin its commit for planning and applying. Leave the receiving repository's branch, index, and Git configuration intact. If the requested source or ref cannot be resolved or fetched, report that the update check could not complete.
- **Explicit override.** Use a local checkout or a non-default ref only when the user requests it for this run. Pin a commit even for a local checkout, and identify the override and resolved ref in the plan.
- **Baseline.** Use the last reviewed source commit to identify upstream changes through the target commit. If the record is missing, use the first-run workflow. If the source differs from the record, the baseline commit is unavailable, or the target does not descend from it, explain the issue and ask before using the first-run comparison.
- **Local state.** Compare affected paths in the working tree with the baseline and target. Check staged changes as well as unstaged and untracked files. Skip writes where the working tree already matches the target, and surface staged differences that a proposed change would affect.
- **Scope.** Match by repository-relative path under `.agents/` and `.codex/`. Exclude `.agents/ai-setup-sync.json` from artifact comparisons because it records the receiving repository's sync history. Review skill updates file by file, including supporting files.

### First run

1. Compare the local setup directly with the pinned source snapshot. Show differences for files present on both sides and ask which versions to keep. Keep local-only files by default.
2. Offer upstream-only standalone artifacts as optional additions. Include missing dependencies for proposed selections and check what would break. If a replacement drops a link and its former target appears unused, ask before removing it because there is no baseline to verify local edits.
3. Use the pinned commit as the first baseline once the approved routine review is complete and verification succeeds.

## 2. Build the change list

| What changed | What to propose |
| --- | --- |
| Upstream updated an installed artifact | Update files that match their baseline versions and include newly added supporting files. Review each removed supporting file for consumers. If a local file differs from both versions, show the difference and ask which to use. |
| An adopted or updated artifact adds a link | Include missing dependencies from the pinned source and follow their links. If a target is unavailable or the local copy conflicts with the dependency, show the chain and ask for a decision. |
| An accepted update drops a link | Keep the former target if a retained setup artifact still uses it. Propose cleanup only if it matches the baseline and has no remaining consumers. Escalate local differences or unclear usage. |
| Upstream added or removed a standalone artifact since the baseline and a local change would result | Report it and ask whether to add or remove it. Apply the dependency rule for a newly required addition. Ask about a standalone upstream removal even if an update also drops its last link. |
| An artifact exists on one side with no relevant upstream or dependency change | Leave it as is. |

### Check what would break

- **Within the setup.** Resolve relative paths from where they are used and check sub-agent IDs in Markdown, instructions, and configuration. Check the planned result, including the current versions of files whose updates were declined or deferred. Block actions that would break a retained artifact's link until the dependency is resolved.
- **Outside the setup.** Before updating, moving, or removing an artifact, check for consumers outside the sync scope, such as a root `AGENTS.md`, project configuration, or scripts. If a reference would break, **block the action until the user resolves it**. Show the artifact, consumer path, affected reference, and decision needed. Leave those consumer files for the user to resolve.
- **Renames.** Review the old path as a removal and the new path as an addition. Show the actions together.

## 3. Present the plan and apply

1. **Present.** Show the source, resolved ref, and pinned commit, then **Needs your decision** followed by **Proposed changes**. Aim for one line per action with the artifact path, reason, and affected consumer or dependent paths. Group related files under their skill when helpful. Say when no changes apply. A check-only request ends with the report.
2. **Get approval.** Recheck affected dependencies and consumers when decisions change the plan. Obtain approval for the resulting plan before editing files or updating the baseline. If the user defers a decision, offer to apply independent changes whose dependencies still work.
3. **Apply.** Recheck affected paths for local changes since review and revisit any differences. Check paths and symlinks, then apply only the approved changes. For each addition or replacement, copy the file bytes directly from the pinned commit via Git or a raw download addressed by commit ID.
4. **Verify and record.** Verify that copied files match the pinned source byte for byte, and check dependency links and the local diff against the plan. Advance the baseline only after an approved routine review is complete and verification succeeds. On a deferred decision or interrupted application, keep the previous record and report any partial changes. On the next run, recompute the plan from that baseline and the current working tree, including link changes from updates already applied. Explicit overrides leave the record intact.

## Sync record

Store only these fields in `.agents/ai-setup-sync.json` in the receiving repository.

| Field | What to record |
| --- | --- |
| `source` | Remote used for the last approved routine review. |
| `ref` | Default branch at that review. Resolve the current default branch from the remote on each routine run. |
| `last_reviewed_commit` | Full commit ID from that review. |
