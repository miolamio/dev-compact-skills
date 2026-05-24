---
name: dev-checkpoint
description: Save a manual Claude Code checkpoint into .dev without compacting or clearing context.
disable-model-invocation: true
argument-hint: [optional checkpoint note]
---

Create a manual checkpoint.

Do not run `/compact`.
Do not clear the session.
Do not continue implementation after writing the checkpoint unless the user asks.

Write, using a UTC timestamp formatted as `YYYYMMDD-HHMMSS`:

- `.dev/handoffs/summaries/<UTC timestamp>-manual-checkpoint.md`
- `.dev/handoffs/prompts/<UTC timestamp>-manual-checkpoint.md`
- `.dev/state/latest-handoff.json` — JSON with `generated_at`, `trigger: "manual-checkpoint"`, `summary_path`, `prompt_path`.

Also update the pointer files at the `.dev/` root so the `SessionStart`
injector can pick them up on the next session:

- `.dev/latest-summary.md`
- `.dev/latest-prompt.md`

The summary must include:

## Objective
## Acceptance criteria
## Constraints
## Decisions
## Files touched / inspected
## Current state
## Commands / tests
## Open issues
## Next steps

The continuation prompt must be directly pasteable into a fresh Claude Code session.

After writing the files, respond with:

1. Paths written.
2. One-line summary of the current state.
3. Recommendation: run `/compact` manually if the user wants to clean context now.

Additional user notes:

$ARGUMENTS
