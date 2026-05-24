# dev-compact-skills

A reusable Claude Code bundle that ships:

1. A `.dev/` local workspace standard for handoffs, research, reviews, logs, scratch, and Playwright artifacts.
2. A semi-automatic compact flow that **disables auto-compact** and offers the user a checkpoint at a configurable threshold (defaults: soft at 25%, hard at 30%).

## What's in the bundle

| Path | Purpose |
|---|---|
| `.claude/settings.json` | `DISABLE_AUTO_COMPACT=1`, statusLine, hooks for SessionStart/Stop/PreCompact/PostCompact. |
| `.claude/hooks/ensure-dev-workspace.py` | Idempotently create `.dev/` and patch `.gitignore` on session start. |
| `.claude/hooks/context-statusline.py` | Track context %, write state, set offer flag at threshold. |
| `.claude/hooks/offer-manual-compact.py` | Stop hook: ask the user to choose `/dev-checkpoint`, `/compact`, or `continue without compact` (English; the hard-threshold variant omits the skip option). |
| `.claude/hooks/block-auto-compact.py` | PreCompact safeguard against auto-compact. |
| `.claude/hooks/save-compact-handoff.py` | After manual `/compact`, save summary + continuation prompt + state reset. |
| `.claude/hooks/inject-latest-handoff.py` | After resume/clear/compact, inject latest summary into context. |
| `.claude/skills/dev-workspace/` | Ambient convention. |
| `.claude/skills/dev-init/` | `/dev-init` — manual workspace bootstrap. |
| `.claude/skills/dev-checkpoint/` | `/dev-checkpoint [note]` — save handoff without compact. |
| `.claude/skills/dev-research/` | `/dev-research [topic]` — research package scaffolder. |
| `.claude/skills/dev-review/` | `/dev-review [target]` — review log scaffolder. |
| `.claude/skills/dev-artifact/` | `/dev-artifact [purpose]` — artifact filing rules. |
| `.claude/skills/dev-clean/` | `/dev-clean [scope]` — safe cleanup with confirmation. |

## Install in another project

```bash
cp -r .claude /path/to/other/project/
cd /path/to/other/project
# next session start will create .dev/ and patch .gitignore automatically
```

## Develop

```bash
python3 -m pip install pytest
python3 -m pytest
```

## Configure thresholds

Environment variables read by `context-statusline.py`:

- `CLAUDE_HANDOFF_SOFT_THRESHOLD` — used-percentage at which to offer a checkpoint with three options including `continue without compact` (default `25`).
- `CLAUDE_HANDOFF_HARD_THRESHOLD` — used-percentage at which the offer omits the skip option (default `30`).
- `CLAUDE_HANDOFF_REMIND_STEP` — bucket size for re-offering (default `5`).

## Source of truth

The bundle itself — `.claude/settings.json`, `.claude/hooks/*.py`, `.claude/skills/*/SKILL.md` — is the spec. The hook constants `DEV_DIRS` and `GITIGNORE_LINES` in `ensure-dev-workspace.py` are canonical. Original design notes live locally in `.dev/docs/spec/` and are not committed.
