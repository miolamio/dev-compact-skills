# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

This is a **design-and-build repo for a reusable Claude Code "dev workspace" standard**. The deliverable is a committable bundle of `.claude/skills/dev-*` skills, `.claude/hooks/*.py` Python hooks, and a `.claude/settings.json` that other projects drop in to get:

1. A `.dev/` local workspace convention (gitignored, never source-of-truth).
2. A user-driven checkpoint/compact flow that **replaces** auto-compact.

Note: the spec is in `docs/spec/req-1.md` and `docs/spec/req-2.md`. The actual `.claude/skills/` and `.claude/hooks/` directories described in those specs are **not yet implemented** in this repo — building them is the project work. Read the spec before making changes.

## Spec sources (authoritative)

- `docs/spec/req-1.md` — context-threshold + manual compact flow (settings, all 5 hook scripts, `/checkpoint` command).
- `docs/spec/req-2.md` — supersedes req-1's `.development/` paths with `.dev/` and expands into 7 skills (`dev-workspace`, `dev-init`, `dev-checkpoint`, `dev-research`, `dev-review`, `dev-artifact`, `dev-clean`) plus a `SessionStart` ensure-dev-workspace hook.

When the two specs disagree, **req-2 wins** (it explicitly migrates `.development/` → `.dev/` and `.development/summaries|prompts` → `.dev/handoffs/summaries|prompts`).

## Core design invariants

These are non-negotiable — they motivate the entire architecture:

- **No auto-compact.** Settings must include `"env": { "DISABLE_AUTO_COMPACT": "1" }` and a `PreCompact` hook with `matcher: "auto"` that returns `decision: "block"` as a belt-and-suspenders guard. Manual `/compact` must remain available.
- **Two-tier offer, don't act.** Two thresholds on `used_percentage` (defaults: `CLAUDE_HANDOFF_SOFT_THRESHOLD=25`, `CLAUDE_HANDOFF_HARD_THRESHOLD=30`). At ≥25% the status line writes the flag with `offer_level="soft"` and the `Stop` hook emits `decision:"block"` with three options (`/checkpoint`, `/compact`, `continue without compact`). At ≥30% the level escalates to `"hard"` and the hook emits a stronger English message that omits the `continue without compact` option. Never compact mid-tool-loop. The `used_percentage` is read from the payload's `context_window.used_percentage`, falling back to `100 - remaining_percentage` if absent.
- **Hysteresis on the offer.** `REMIND_STEP=5` buckets — once offered at bucket N, don't re-offer until bucket N+5. Bucket boundaries (25, 30, 35, …) align with the two thresholds so a soft offer at bucket 25 naturally escalates to hard at bucket 30. State fields: `last_offered_bucket`, `current_bucket`, `offer_bucket`, `offer_level`, `needs_compact_offer`, `soft_threshold`, `hard_threshold`.
- **`.dev/` is never committed.** The `SessionStart` hook must idempotently append `.dev/`, `.development/`, `playwright-report/`, `test-results/`, `blob-report/` to `.gitignore` if missing.
- **Repository state is authoritative.** Handoff summaries and continuation prompts in `.dev/handoffs/` are evidence/context, not source of truth. The continuation prompt template explicitly says so.
- **Skills with side effects use `disable-model-invocation: true`** (e.g., `dev-init`, `dev-checkpoint`, `dev-clean`) so Claude doesn't fire them autonomously. `dev-workspace` is the only ambient skill.

## Target structure to produce

```
.claude/
├── settings.json                         # DISABLE_AUTO_COMPACT, statusLine, all 4 hook events
├── hooks/
│   ├── ensure-dev-workspace.py           # SessionStart: mkdir tree, seed README, patch .gitignore
│   ├── context-statusline.py             # statusLine: writes .dev/state/context-state.json
│   ├── offer-manual-compact.py           # Stop: emits decision:"block" once per bucket; soft text at >=25%, hard text at >=30%
│   ├── block-auto-compact.py             # PreCompact matcher:"auto": always block
│   ├── save-compact-handoff.py           # PostCompact matcher:"manual": writes summary+prompt
│   └── inject-latest-handoff.py          # SessionStart matcher:"compact|clear|resume": stdout injection
└── skills/
    ├── dev-workspace/SKILL.md            # ambient convention doc
    ├── dev-init/SKILL.md                 # disable-model-invocation
    ├── dev-checkpoint/SKILL.md           # disable-model-invocation
    ├── dev-research/SKILL.md
    ├── dev-review/SKILL.md
    ├── dev-artifact/SKILL.md
    └── dev-clean/SKILL.md                # disable-model-invocation
```

The `.dev/` tree the `ensure-dev-workspace.py` hook creates is enumerated in `req-2.md` §6.A — keep that list as the single source of truth; don't duplicate it elsewhere.

## Hook I/O contract (easy to get wrong)

- All hooks read JSON from **stdin**. Resolve project root as `os.environ["CLAUDE_PROJECT_DIR"] or payload["cwd"] or os.getcwd()`.
- The status line command is invoked as a shell command and must print one short line to stdout — its side effect is writing `.dev/state/context-state.json`. Read `payload["context_window"]["used_percentage"]`, falling back to `100 - payload["context_window"]["remaining_percentage"]`; if neither is present, print `context: n/a` and exit 0.
- `Stop` hook must check `payload.get("stop_hook_active")` and bail early — otherwise it loops.
- Hook responses use `print(json.dumps({...}))`. To halt Claude: `{"decision": "block", "reason": "..."}`. To inject context (SessionStart): print plain text to stdout, no JSON envelope.
- JSON writes go through a `tmp` file then `os.replace()` for atomicity — see `write_json` in `req-1.md` §2.

## Slash commands vs skills

`req-1.md` proposes `.claude/commands/checkpoint.md`; `req-2.md` replaces it with `.claude/skills/dev-checkpoint/SKILL.md`. **Use the skill form** — that's the project's stated direction. Don't ship both.

## Out of scope

- Don't invent build/test tooling. There is no package manager, no test runner, no lint config in this repo and the spec doesn't call for any. The Python hooks are stdlib-only.
- Don't pre-create `.dev/` subdirectories in this repo — they're created at runtime in *consumer* projects by the `ensure-dev-workspace.py` hook.
- User-facing prompts in `offer-manual-compact.py` are in English (two templates: `SOFT_BODY`, `HARD_BODY`) and shown verbatim. The original spec drafted them in Russian; the implemented contract is English.
