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
5. Never delete `latest-handoff.json`, latest summary, latest prompt, or active session files unless explicitly requested.
