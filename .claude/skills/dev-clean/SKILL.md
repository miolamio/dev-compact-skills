---
name: dev-clean
description: Propose or perform cleanup of old local .dev materials. Never delete without showing what will be removed.
disable-model-invocation: true
argument-hint: [scope or age, e.g. older-than-7-days]
---

Clean `.dev` according to:

$ARGUMENTS

Rules:

1. First inspect `.dev`.
2. Group candidates by category:
   - old sessions
   - old logs
   - old Playwright artifacts
   - old screenshots
   - old external repos
   - old scratch files
   - archive candidates
3. Show a deletion plan.
4. Do not delete until the user explicitly confirms.
5. Never delete the following without an explicit user request that names them:
   - `.dev/state/context-state.json` (active threshold/offer state used by hooks);
   - `.dev/state/index.json`;
   - `.dev/state/latest-handoff.json`;
   - `.dev/latest-summary.md` and `.dev/latest-prompt.md` (handoff pointers read on session start);
   - the most recent file in `.dev/handoffs/summaries/` and `.dev/handoffs/prompts/`;
   - any active session directory in `.dev/sessions/`;
   - `.dev/README.md`.
