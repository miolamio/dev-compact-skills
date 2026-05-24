---
name: dev-workspace
description: Use when the user needs a place for temporary development materials — research notes, code review logs, Playwright artifacts, screenshots, logs, external reference repos, scratch scripts, or Claude handoffs. Routes everything to the local `.dev/` workspace, which is gitignored and never source-of-truth.
---

# .dev workspace convention

Use `.dev` as the local development workspace.

`.dev` is ignored by Git and must never be used as source-of-truth production code.

Tracked project files belong in normal repository locations.
Temporary, noisy, investigative, or AI-session-specific files belong in `.dev`.

## Directory map

- `.dev/state` — machine-readable state for hooks and skills (`context-state.json`, `latest-handoff.json`, `index.json`).
- `.dev/handoffs/summaries` — checkpoint and compact summaries.
- `.dev/handoffs/prompts` — continuation prompts.
- `.dev/latest-summary.md`, `.dev/latest-prompt.md` — pointer files to the most recent handoff; written by `/dev-checkpoint` and the `PostCompact` hook, read by the `SessionStart` injector.
- `.dev/sessions` — per-session notes, todos, decisions, command logs.
- `.dev/research` — investigation packages.
- `.dev/external/repos` — cloned reference repositories.
- `.dev/reviews` — code-review logs and findings.
- `.dev/logs` — command, test, build, server, hook, Claude logs.
- `.dev/artifacts` — screenshots, Playwright traces/videos/reports, coverage, profiles.
- `.dev/scratch` — temporary scripts, prototypes, patches, tmp files.
- `.dev/archive` — old local material retained temporarily.

## Rules

1. Always ensure `.dev/` is present in `.gitignore`.
2. Do not commit `.dev` contents.
3. Put temporary screenshots, Playwright output, logs, and throwaway scripts in `.dev`.
4. Put external reference repos under `.dev/external/repos` or under a specific `.dev/research/<topic>/repos`.
5. When research becomes durable team knowledge, promote the result to tracked docs.
6. When scratch code becomes useful, promote it to a tracked `scripts/`, `tools/`, or app-specific location.
7. Do not store secrets in `.dev`.
8. Treat repository state as authoritative; `.dev` is supporting context and evidence.
