# Dev Workspace + Semi-Automatic Compact Flow Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a committable bundle of `.claude/skills/dev-*` skills + `.claude/hooks/*.py` hooks + `.claude/settings.json` that establish a `.dev/` local workspace standard and replace auto-compact with a user-driven checkpoint flow at ≥75% context.

**Architecture:** Two layered subsystems sharing a `.dev/` directory contract. Phase 1 ships the workspace bundle (one SessionStart hook + 6 skills). Phase 2 ships the compact flow (status-line sensor + 4 lifecycle hooks + `dev-checkpoint` skill) which writes to `.dev/state/` and `.dev/handoffs/` paths created by Phase 1. Hooks are stdlib-only Python; skills are markdown with YAML frontmatter. Tests live in `tests/` and invoke each hook as a subprocess with synthetic stdin JSON, asserting on file-system side effects and stdout.

**Tech Stack:** Python 3.11+ (stdlib only for hooks), pytest (dev only), Claude Code hook protocol (stdin JSON, stdout JSON `decision:"block"` or plain text for SessionStart injections).

**Spec sources (read before starting):**
- `.dev/req-1.md` — original compact flow design (uses `.development/` paths — superseded).
- `.dev/req-2.md` — current target: `.dev/` paths, 7 skills, 6 hooks. **When the two specs disagree, req-2 wins.**

**Authoritative facts to reuse without re-deriving:**
- Directory tree to create: `req-2.md` §6.A `DEV_DIRS` list (28 paths).
- `.gitignore` lines: `.dev/`, `.development/`, `playwright-report/`, `test-results/`, `blob-report/`.
- Russian offer text in `offer-manual-compact.py` is a **verbatim contract** — copy character-for-character.
- Resolve project root in every hook as: `os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or os.getcwd()`.
- Atomic JSON writes: write to `path.with_suffix(path.suffix + ".tmp")` then `tmp.replace(path)`.

---

## File Structure

**Created in this plan:**
```
.claude/
├── settings.json
├── hooks/
│   ├── ensure-dev-workspace.py
│   ├── context-statusline.py
│   ├── offer-manual-compact.py
│   ├── block-auto-compact.py
│   ├── save-compact-handoff.py
│   └── inject-latest-handoff.py
└── skills/
    ├── dev-workspace/SKILL.md
    ├── dev-init/SKILL.md
    ├── dev-checkpoint/SKILL.md
    ├── dev-research/SKILL.md
    ├── dev-review/SKILL.md
    ├── dev-artifact/SKILL.md
    └── dev-clean/SKILL.md
.gitignore
README.md
pyproject.toml
requirements-dev.txt
tests/
├── conftest.py
├── test_ensure_dev_workspace.py
├── test_context_statusline.py
├── test_offer_manual_compact.py
├── test_block_auto_compact.py
├── test_save_compact_handoff.py
├── test_inject_latest_handoff.py
└── test_skills_frontmatter.py
```

**Each file's responsibility:**

| File | Responsibility |
|---|---|
| `ensure-dev-workspace.py` | SessionStart: idempotently create `.dev/` tree, seed README + state index, append missing lines to project `.gitignore`. |
| `context-statusline.py` | statusLine: read `context_window.used_percentage` from stdin, write threshold/bucket state to `.dev/state/context-state.json`, print one short line. |
| `offer-manual-compact.py` | Stop: read state; if `needs_compact_offer`, emit `decision:"block"` with Russian prompt asking user to choose `/checkpoint`, `/compact`, or "продолжай"; bail early on `stop_hook_active`. |
| `block-auto-compact.py` | PreCompact (matcher `auto`): always `decision:"block"` — belt-and-suspenders against auto-compact. |
| `save-compact-handoff.py` | PostCompact (matcher `manual`): write summary + continuation prompt + `latest-*` mirrors + reset `needs_compact_offer`. |
| `inject-latest-handoff.py` | SessionStart (matcher `compact|clear|resume`): print latest summary + prompt as plain text for context injection (truncated). |
| `dev-workspace/SKILL.md` | Ambient convention doc (no `disable-model-invocation`). |
| `dev-init/SKILL.md` | Manual `/dev-init` (`disable-model-invocation: true`). |
| `dev-checkpoint/SKILL.md` | Manual `/dev-checkpoint` (`disable-model-invocation: true`). |
| `dev-research/SKILL.md` | `/dev-research <topic>` package scaffolder. |
| `dev-review/SKILL.md` | `/dev-review <target>` review-log scaffolder. |
| `dev-artifact/SKILL.md` | `/dev-artifact <purpose>` artifact filing rules. |
| `dev-clean/SKILL.md` | `/dev-clean <scope>` (`disable-model-invocation: true`). |
| `settings.json` | Wire `DISABLE_AUTO_COMPACT=1`, statusLine command, all four hook events. |
| `tests/conftest.py` | `tmp_project` fixture and `run_hook` helper that invokes a hook as a subprocess with stdin JSON and `CLAUDE_PROJECT_DIR` set. |

---

# Phase 0 — Repo bootstrap

### Task 0.1: Initialize git repo and baseline `.gitignore`

**Files:**
- Create: `.gitignore`
- Create: `README.md`

- [ ] **Step 1: Initialize the repo**

```bash
cd /Users/codegeek/src/dev-compact-skills
git init -b main
```

Expected: `Initialized empty Git repository in /Users/codegeek/src/dev-compact-skills/.git/`

- [ ] **Step 2: Write `.gitignore`**

```gitignore
# Local development workspace / AI workspace
.dev/
.development/

# Common fallback artifact dirs if tools were not redirected into .dev
playwright-report/
test-results/
blob-report/

# Python
__pycache__/
*.pyc
.pytest_cache/
.venv/
venv/
```

- [ ] **Step 3: Write a stub `README.md`**

```markdown
# dev-compact-skills

A reusable Claude Code bundle: `.claude/skills/dev-*` + `.claude/hooks/*.py` that establish a `.dev/` local workspace standard and replace auto-compact with a user-driven checkpoint flow at ≥75% context.

See `CLAUDE.md` for design invariants and `.dev/req-1.md` / `.dev/req-2.md` for the source spec.
```

- [ ] **Step 4: Commit**

```bash
git add .gitignore README.md CLAUDE.md .dev/req-1.md .dev/req-2.md
git commit -m "chore: bootstrap repo with gitignore and README"
```

Expected: a single commit on `main`.

---

### Task 0.2: Set up pytest harness

**Files:**
- Create: `pyproject.toml`
- Create: `requirements-dev.txt`
- Create: `tests/__init__.py`
- Create: `tests/conftest.py`

- [ ] **Step 1: Write `pyproject.toml`**

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
python_files = ["test_*.py"]
addopts = "-q"
```

- [ ] **Step 2: Write `requirements-dev.txt`**

```
pytest>=8.0
```

- [ ] **Step 3: Create empty `tests/__init__.py`**

(empty file — keeps tooling happy on older Python)

- [ ] **Step 4: Write `tests/conftest.py`**

```python
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest


REPO_ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def tmp_project(tmp_path: Path) -> Path:
    """A fresh fake project directory with no .dev/, no .gitignore."""
    return tmp_path


@pytest.fixture
def run_hook():
    """
    Invoke a hook script as a subprocess with stdin JSON and
    CLAUDE_PROJECT_DIR pointing at the project dir under test.

    Returns CompletedProcess. Caller asserts on returncode/stdout/stderr
    and inspects the project_dir for side effects.
    """

    def _run(hook_relpath: str, payload: dict, project_dir: Path,
             extra_env: dict | None = None) -> subprocess.CompletedProcess:
        hook_path = REPO_ROOT / hook_relpath
        env = {
            "CLAUDE_PROJECT_DIR": str(project_dir),
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME": os.environ.get("HOME", str(project_dir)),
        }
        if extra_env:
            env.update(extra_env)
        return subprocess.run(
            [sys.executable, str(hook_path)],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            env=env,
            cwd=str(project_dir),
            timeout=10,
        )

    return _run
```

- [ ] **Step 5: Verify pytest collects zero tests cleanly**

```bash
python3 -m pip install --user -r requirements-dev.txt
python3 -m pytest --collect-only
```

Expected: `no tests ran` exit 5 — that is fine before any tests exist.

- [ ] **Step 6: Commit**

```bash
git add pyproject.toml requirements-dev.txt tests/__init__.py tests/conftest.py
git commit -m "chore: pytest harness with hook subprocess runner"
```

---

# Phase 1 — Dev workspace skill bundle

### Task 1.1: `ensure-dev-workspace.py` creates the directory tree

**Files:**
- Create: `.claude/hooks/ensure-dev-workspace.py`
- Test: `tests/test_ensure_dev_workspace.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_ensure_dev_workspace.py
import json
from pathlib import Path


HOOK = ".claude/hooks/ensure-dev-workspace.py"

EXPECTED_DIRS = [
    ".dev/state",
    ".dev/handoffs/summaries",
    ".dev/handoffs/prompts",
    ".dev/sessions",
    ".dev/research",
    ".dev/external/repos",
    ".dev/external/docs",
    ".dev/external/datasets",
    ".dev/reviews",
    ".dev/logs/claude",
    ".dev/logs/commands",
    ".dev/logs/tests",
    ".dev/logs/build",
    ".dev/logs/server",
    ".dev/logs/hooks",
    ".dev/logs/code-review",
    ".dev/artifacts/screenshots",
    ".dev/artifacts/playwright/screenshots",
    ".dev/artifacts/playwright/traces",
    ".dev/artifacts/playwright/videos",
    ".dev/artifacts/playwright/test-results",
    ".dev/artifacts/playwright/html-report",
    ".dev/artifacts/coverage",
    ".dev/artifacts/profiles",
    ".dev/artifacts/reports",
    ".dev/scratch/scripts",
    ".dev/scratch/prototypes",
    ".dev/scratch/patches",
    ".dev/scratch/tmp",
    ".dev/archive",
]


def test_creates_full_dev_tree(tmp_project: Path, run_hook):
    result = run_hook(HOOK, {"cwd": str(tmp_project)}, tmp_project)
    assert result.returncode == 0, result.stderr
    for rel in EXPECTED_DIRS:
        assert (tmp_project / rel).is_dir(), f"missing {rel}"
```

- [ ] **Step 2: Run test to verify it fails**

```bash
python3 -m pytest tests/test_ensure_dev_workspace.py::test_creates_full_dev_tree -v
```

Expected: FAIL — hook file does not exist.

- [ ] **Step 3: Write minimal hook implementation**

`.claude/hooks/ensure-dev-workspace.py`:

```python
#!/usr/bin/env python3

import json
import os
import sys
from pathlib import Path


DEV_DIRS = [
    ".dev/state",
    ".dev/handoffs/summaries",
    ".dev/handoffs/prompts",
    ".dev/sessions",
    ".dev/research",
    ".dev/external/repos",
    ".dev/external/docs",
    ".dev/external/datasets",
    ".dev/reviews",
    ".dev/logs/claude",
    ".dev/logs/commands",
    ".dev/logs/tests",
    ".dev/logs/build",
    ".dev/logs/server",
    ".dev/logs/hooks",
    ".dev/logs/code-review",
    ".dev/artifacts/screenshots",
    ".dev/artifacts/playwright/screenshots",
    ".dev/artifacts/playwright/traces",
    ".dev/artifacts/playwright/videos",
    ".dev/artifacts/playwright/test-results",
    ".dev/artifacts/playwright/html-report",
    ".dev/artifacts/coverage",
    ".dev/artifacts/profiles",
    ".dev/artifacts/reports",
    ".dev/scratch/scripts",
    ".dev/scratch/prototypes",
    ".dev/scratch/patches",
    ".dev/scratch/tmp",
    ".dev/archive",
]


def project_root(payload: dict) -> Path:
    return Path(
        os.environ.get("CLAUDE_PROJECT_DIR")
        or payload.get("cwd")
        or os.getcwd()
    ).resolve()


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        payload = {}

    root = project_root(payload)
    for rel in DEV_DIRS:
        (root / rel).mkdir(parents=True, exist_ok=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 4: Run test to verify it passes**

```bash
python3 -m pytest tests/test_ensure_dev_workspace.py::test_creates_full_dev_tree -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add .claude/hooks/ensure-dev-workspace.py tests/test_ensure_dev_workspace.py
git commit -m "feat(hooks): create .dev/ tree on SessionStart"
```

---

### Task 1.2: `ensure-dev-workspace.py` patches `.gitignore` idempotently

**Files:**
- Modify: `.claude/hooks/ensure-dev-workspace.py`
- Test: `tests/test_ensure_dev_workspace.py`

- [ ] **Step 1: Append failing tests**

Append to `tests/test_ensure_dev_workspace.py`:

```python
GITIGNORE_LINES = [
    ".dev/",
    ".development/",
    "playwright-report/",
    "test-results/",
    "blob-report/",
]


def test_creates_gitignore_when_missing(tmp_project: Path, run_hook):
    result = run_hook(HOOK, {"cwd": str(tmp_project)}, tmp_project)
    assert result.returncode == 0, result.stderr
    text = (tmp_project / ".gitignore").read_text(encoding="utf-8")
    for line in GITIGNORE_LINES:
        assert line in text.splitlines(), f"missing {line!r}"


def test_appends_only_missing_lines(tmp_project: Path, run_hook):
    gi = tmp_project / ".gitignore"
    gi.write_text(".dev/\n# pre-existing comment\nnode_modules\n", encoding="utf-8")

    result = run_hook(HOOK, {"cwd": str(tmp_project)}, tmp_project)
    assert result.returncode == 0, result.stderr

    lines = gi.read_text(encoding="utf-8").splitlines()
    assert lines.count(".dev/") == 1, "should not double-append .dev/"
    assert "node_modules" in lines, "must preserve user content"
    assert ".development/" in lines, "missing line should be appended"


def test_idempotent_on_second_run(tmp_project: Path, run_hook):
    run_hook(HOOK, {"cwd": str(tmp_project)}, tmp_project)
    first = (tmp_project / ".gitignore").read_text(encoding="utf-8")
    run_hook(HOOK, {"cwd": str(tmp_project)}, tmp_project)
    second = (tmp_project / ".gitignore").read_text(encoding="utf-8")
    assert first == second
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
python3 -m pytest tests/test_ensure_dev_workspace.py -v
```

Expected: 3 FAIL (gitignore not yet patched), 1 PASS (tree creation).

- [ ] **Step 3: Extend the hook to patch `.gitignore`**

Add at module level (above `def main`):

```python
GITIGNORE_LINES = [
    ".dev/",
    ".development/",
    "playwright-report/",
    "test-results/",
    "blob-report/",
]


def patch_gitignore(root: Path) -> None:
    path = root / ".gitignore"
    existing = path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""
    existing_lines = existing.splitlines()
    missing = [line for line in GITIGNORE_LINES if line not in existing_lines]
    if not missing:
        return

    prefix = ""
    if existing and not existing.endswith("\n"):
        prefix = "\n"

    with path.open("a", encoding="utf-8") as f:
        f.write(prefix)
        f.write("\n# Local development workspace / AI workspace\n")
        for line in missing:
            f.write(f"{line}\n")
```

In `main()`, after the `mkdir` loop:

```python
    patch_gitignore(root)
    return 0
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
python3 -m pytest tests/test_ensure_dev_workspace.py -v
```

Expected: 4 PASS.

- [ ] **Step 5: Commit**

```bash
git add .claude/hooks/ensure-dev-workspace.py tests/test_ensure_dev_workspace.py
git commit -m "feat(hooks): idempotent .gitignore patching"
```

---

### Task 1.3: `ensure-dev-workspace.py` seeds `.dev/README.md` and state index

**Files:**
- Modify: `.claude/hooks/ensure-dev-workspace.py`
- Test: `tests/test_ensure_dev_workspace.py`

- [ ] **Step 1: Append failing tests**

```python
def test_seeds_readme_when_missing(tmp_project: Path, run_hook):
    run_hook(HOOK, {"cwd": str(tmp_project)}, tmp_project)
    readme = tmp_project / ".dev" / "README.md"
    assert readme.exists()
    text = readme.read_text(encoding="utf-8")
    assert "Local development workspace" in text
    assert "ignored by Git" in text


def test_does_not_overwrite_existing_readme(tmp_project: Path, run_hook):
    (tmp_project / ".dev").mkdir()
    readme = tmp_project / ".dev" / "README.md"
    readme.write_text("user content\n", encoding="utf-8")
    run_hook(HOOK, {"cwd": str(tmp_project)}, tmp_project)
    assert readme.read_text(encoding="utf-8") == "user content\n"


def test_seeds_state_index(tmp_project: Path, run_hook):
    run_hook(HOOK, {"cwd": str(tmp_project)}, tmp_project)
    index = tmp_project / ".dev" / "state" / "index.json"
    assert index.exists()
    import json as _json
    assert _json.loads(index.read_text(encoding="utf-8")) == {}
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
python3 -m pytest tests/test_ensure_dev_workspace.py -v
```

Expected: 3 new FAIL.

- [ ] **Step 3: Add seeding logic**

Add at module level:

```python
README = """# .dev

Local development workspace.

This directory is intentionally ignored by Git.

Use it for temporary development materials:

- Claude Code handoffs
- session notes
- research notes
- external reference repos
- code review logs
- command/test/build logs
- Playwright screenshots, traces, videos, reports
- scratch scripts and prototypes

Do not store secrets here.
Do not treat this directory as source-of-truth.
Promote durable knowledge into tracked docs.
"""
```

In `main()`, after `patch_gitignore(root)`:

```python
    readme = root / ".dev" / "README.md"
    if not readme.exists():
        readme.write_text(README, encoding="utf-8")

    index = root / ".dev" / "state" / "index.json"
    if not index.exists():
        index.write_text("{}\n", encoding="utf-8")
```

- [ ] **Step 4: Run tests**

```bash
python3 -m pytest tests/test_ensure_dev_workspace.py -v
```

Expected: 7 PASS total.

- [ ] **Step 5: Commit**

```bash
git add .claude/hooks/ensure-dev-workspace.py tests/test_ensure_dev_workspace.py
git commit -m "feat(hooks): seed .dev/README.md and state/index.json"
```

---

### Task 1.4: `dev-workspace` SKILL.md (ambient convention)

**Files:**
- Create: `.claude/skills/dev-workspace/SKILL.md`

- [ ] **Step 1: Write the file**

```markdown
---
name: dev-workspace
description: Use the local .dev workspace for temporary development materials, research notes, code review logs, Playwright artifacts, screenshots, logs, external reference repos, scratch scripts, and Claude handoffs.
---

# .dev workspace convention

Use `.dev` as the local development workspace.

`.dev` is ignored by Git and must never be used as source-of-truth production code.

Tracked project files belong in normal repository locations.
Temporary, noisy, investigative, or AI-session-specific files belong in `.dev`.

## Directory map

- `.dev/state` — machine-readable state for hooks and skills.
- `.dev/handoffs/summaries` — checkpoint and compact summaries.
- `.dev/handoffs/prompts` — continuation prompts.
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
```

- [ ] **Step 2: Commit**

```bash
git add .claude/skills/dev-workspace/SKILL.md
git commit -m "feat(skills): dev-workspace ambient convention"
```

---

### Task 1.5: `dev-init` SKILL.md (manual workspace bootstrap)

**Files:**
- Create: `.claude/skills/dev-init/SKILL.md`

- [ ] **Step 1: Write the file**

````markdown
---
name: dev-init
description: Initialize the local .dev workspace, create standard directories, and ensure .dev is ignored by Git.
disable-model-invocation: true
---

Initialize `.dev` for this repository.

Do the following:

1. Create the standard `.dev` directory tree:

- `.dev/state`
- `.dev/handoffs/summaries`
- `.dev/handoffs/prompts`
- `.dev/sessions`
- `.dev/research`
- `.dev/external/repos`
- `.dev/external/docs`
- `.dev/external/datasets`
- `.dev/reviews`
- `.dev/logs/claude`
- `.dev/logs/commands`
- `.dev/logs/tests`
- `.dev/logs/build`
- `.dev/logs/server`
- `.dev/logs/hooks`
- `.dev/logs/code-review`
- `.dev/artifacts/screenshots`
- `.dev/artifacts/playwright/screenshots`
- `.dev/artifacts/playwright/traces`
- `.dev/artifacts/playwright/videos`
- `.dev/artifacts/playwright/test-results`
- `.dev/artifacts/playwright/html-report`
- `.dev/artifacts/coverage`
- `.dev/artifacts/profiles`
- `.dev/artifacts/reports`
- `.dev/scratch/scripts`
- `.dev/scratch/prototypes`
- `.dev/scratch/patches`
- `.dev/scratch/tmp`
- `.dev/archive`

2. Ensure `.gitignore` contains:

```gitignore
.dev/
.development/
playwright-report/
test-results/
blob-report/
```

3. Create `.dev/README.md` explaining that `.dev` is local, ignored, temporary, and not source-of-truth.

4. Create `.dev/state/index.json` if missing.

5. Report only:

- directories created;
- `.gitignore` status;
- next recommended command.
````

- [ ] **Step 2: Commit**

```bash
git add .claude/skills/dev-init/SKILL.md
git commit -m "feat(skills): dev-init manual bootstrap"
```

---

### Task 1.6: `dev-research` SKILL.md

**Files:**
- Create: `.claude/skills/dev-research/SKILL.md`

- [ ] **Step 1: Write the file**

```markdown
---
name: dev-research
description: Create or update a structured research package under .dev/research for investigations, external sources, reference repos, notes, and evidence.
argument-hint: [topic]
---

Create or update a research package for:

$ARGUMENTS

Use this location:

`.dev/research/<YYYYMMDD-topic-slug>/`

Create or update:

- `brief.md`
- `notes.md`
- `sources.md`
- `snippets/`
- `artifacts/`
- `repos/`

Research package format:

## brief.md

- Research question
- Context
- Constraints
- Current hypothesis
- Summary
- Recommendation
- Follow-up

## sources.md

For every source, record:

- name
- URL or repo URL
- date accessed
- relevant version / branch / commit if applicable
- why it matters

## notes.md

Use concise notes with links to evidence.

If cloning external repos for analysis, put them in:

`.dev/research/<topic>/repos/`

or, if reused across multiple investigations:

`.dev/external/repos/`

Never treat `.dev/research` as final team documentation. If the result is durable, recommend promoting it to tracked docs.
```

- [ ] **Step 2: Commit**

```bash
git add .claude/skills/dev-research/SKILL.md
git commit -m "feat(skills): dev-research package scaffolder"
```

---

### Task 1.7: `dev-review` SKILL.md

**Files:**
- Create: `.claude/skills/dev-review/SKILL.md`

- [ ] **Step 1: Write the file**

```markdown
---
name: dev-review
description: Create a local code review log under .dev/reviews with findings, evidence, checklist, and optional patch notes.
argument-hint: [branch, PR, commit range, or files]
---

Create a code review package for:

$ARGUMENTS

Use:

`.dev/reviews/<YYYYMMDD-target-slug>/`

Create or update:

- `review.md`
- `findings.md`
- `checklist.md`
- `evidence/`
- `patches/`

`findings.md` structure:

# Findings

## Critical

## High

## Medium

## Low

## Notes

For each finding include:

- severity
- file
- location
- issue
- impact
- recommendation
- evidence

Keep review notes local unless the user asks to convert them into a PR comment, GitHub review, issue, or tracked document.
```

- [ ] **Step 2: Commit**

```bash
git add .claude/skills/dev-review/SKILL.md
git commit -m "feat(skills): dev-review log scaffolder"
```

---

### Task 1.8: `dev-artifact` SKILL.md

**Files:**
- Create: `.claude/skills/dev-artifact/SKILL.md`

- [ ] **Step 1: Write the file**

```markdown
---
name: dev-artifact
description: Store temporary screenshots, Playwright traces, videos, reports, profiles, coverage, and command logs under .dev/artifacts or .dev/logs.
argument-hint: [artifact purpose]
---

Store temporary development artifacts for:

$ARGUMENTS

Use these locations:

- Screenshots: `.dev/artifacts/screenshots/`
- Playwright screenshots: `.dev/artifacts/playwright/screenshots/`
- Playwright traces: `.dev/artifacts/playwright/traces/`
- Playwright videos: `.dev/artifacts/playwright/videos/`
- Playwright reports: `.dev/artifacts/playwright/html-report/`
- Test results: `.dev/artifacts/playwright/test-results/`
- Coverage: `.dev/artifacts/coverage/`
- Profiles: `.dev/artifacts/profiles/`
- Generic reports: `.dev/artifacts/reports/`
- Command logs: `.dev/logs/commands/`
- Test logs: `.dev/logs/tests/`
- Build logs: `.dev/logs/build/`
- Server logs: `.dev/logs/server/`

Use timestamped filenames:

`<YYYYMMDD-HHMMSS>-<slug>.<ext>`

After storing an artifact, mention the path and why it was created.
```

- [ ] **Step 2: Commit**

```bash
git add .claude/skills/dev-artifact/SKILL.md
git commit -m "feat(skills): dev-artifact filing rules"
```

---

### Task 1.9: `dev-clean` SKILL.md

**Files:**
- Create: `.claude/skills/dev-clean/SKILL.md`

- [ ] **Step 1: Write the file**

```markdown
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
```

- [ ] **Step 2: Commit**

```bash
git add .claude/skills/dev-clean/SKILL.md
git commit -m "feat(skills): dev-clean safe cleanup"
```

---

### Task 1.10: Skill frontmatter validation test

**Files:**
- Create: `tests/test_skills_frontmatter.py`

This validates every `SKILL.md` parses, has `name` matching its directory, and that `description` exists. Adds a regression net before we forget which skills enabled `disable-model-invocation`.

- [ ] **Step 1: Write the test**

```python
# tests/test_skills_frontmatter.py
from pathlib import Path

import pytest


REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO_ROOT / ".claude" / "skills"

DISABLED_INVOCATION = {"dev-init", "dev-checkpoint", "dev-clean"}


def parse_frontmatter(text: str) -> dict:
    if not text.startswith("---\n"):
        raise ValueError("missing frontmatter")
    end = text.find("\n---\n", 4)
    if end == -1:
        raise ValueError("unterminated frontmatter")
    block = text[4:end]
    out: dict = {}
    for line in block.splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        key, _, value = line.partition(":")
        out[key.strip()] = value.strip()
    return out


@pytest.mark.parametrize("skill_dir", sorted(p for p in SKILLS_DIR.iterdir() if p.is_dir()))
def test_skill_frontmatter(skill_dir: Path):
    skill_md = skill_dir / "SKILL.md"
    assert skill_md.exists(), f"missing SKILL.md in {skill_dir.name}"
    fm = parse_frontmatter(skill_md.read_text(encoding="utf-8"))
    assert fm.get("name") == skill_dir.name, f"name mismatch in {skill_dir.name}"
    assert fm.get("description"), f"missing description in {skill_dir.name}"
    if skill_dir.name in DISABLED_INVOCATION:
        assert fm.get("disable-model-invocation") == "true", \
            f"{skill_dir.name} must set disable-model-invocation: true"
```

- [ ] **Step 2: Run tests to verify they pass for the 6 phase-1 skills**

```bash
python3 -m pytest tests/test_skills_frontmatter.py -v
```

Expected: 6 PASS (dev-checkpoint not yet present — that's fine, it's parametrized over `iterdir()`).

- [ ] **Step 3: Commit**

```bash
git add tests/test_skills_frontmatter.py
git commit -m "test: validate SKILL.md frontmatter"
```

---

### Task 1.11: Phase 1 `settings.json` — register the SessionStart hook

**Files:**
- Create: `.claude/settings.json`

- [ ] **Step 1: Write the minimal settings**

```json
{
  "$schema": "https://json.schemastore.org/claude-code-settings.json",
  "hooks": {
    "SessionStart": [
      {
        "matcher": "startup|resume|clear|compact",
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"$CLAUDE_PROJECT_DIR/.claude/hooks/ensure-dev-workspace.py\"",
            "timeout": 5
          }
        ]
      }
    ]
  }
}
```

- [ ] **Step 2: Validate JSON parses**

```bash
python3 -c "import json; json.load(open('.claude/settings.json'))"
```

Expected: no output, exit 0.

- [ ] **Step 3: Commit**

```bash
git add .claude/settings.json
git commit -m "feat(settings): register SessionStart ensure-dev-workspace hook"
```

**Phase 1 complete.** Consumers who drop this bundle in get `.dev/` auto-created on every session start, plus 6 user-invocable skills. No compact behavior changes yet.

---

# Phase 2 — Semi-automatic compact flow at ≥75%

### Task 2.1: `context-statusline.py` — basic state write

**Files:**
- Create: `.claude/hooks/context-statusline.py`
- Test: `tests/test_context_statusline.py`

The statusLine command runs frequently. It receives `context_window.used_percentage` on stdin, prints one short status line, and writes `.dev/state/context-state.json` as a side effect.

- [ ] **Step 1: Write the failing test**

```python
# tests/test_context_statusline.py
import json
from pathlib import Path


HOOK = ".claude/hooks/context-statusline.py"


def _payload(used: float | None, project_dir: Path) -> dict:
    body = {
        "session_id": "sess-1",
        "transcript_path": "/tmp/t.jsonl",
        "workspace": {"project_dir": str(project_dir)},
        "cwd": str(project_dir),
    }
    if used is not None:
        body["context_window"] = {"used_percentage": used, "remaining_percentage": 100 - used}
    return body


def test_writes_state_below_threshold(tmp_project: Path, run_hook):
    (tmp_project / ".dev" / "state").mkdir(parents=True)
    result = run_hook(HOOK, _payload(40.0, tmp_project), tmp_project)
    assert result.returncode == 0, result.stderr
    assert "40" in result.stdout
    state = json.loads((tmp_project / ".dev" / "state" / "context-state.json").read_text())
    assert state["used_percentage"] == 40.0
    assert state["needs_compact_offer"] is False


def test_no_context_window_in_payload(tmp_project: Path, run_hook):
    (tmp_project / ".dev" / "state").mkdir(parents=True)
    result = run_hook(HOOK, _payload(None, tmp_project), tmp_project)
    assert result.returncode == 0
    assert "n/a" in result.stdout
```

- [ ] **Step 2: Run test to verify it fails**

```bash
python3 -m pytest tests/test_context_statusline.py -v
```

Expected: FAIL — hook does not exist.

- [ ] **Step 3: Write the hook**

`.claude/hooks/context-statusline.py`:

```python
#!/usr/bin/env python3

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path


THRESHOLD = int(os.environ.get("CLAUDE_HANDOFF_THRESHOLD", "75"))
REMIND_STEP = int(os.environ.get("CLAUDE_HANDOFF_REMIND_STEP", "5"))


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def read_json(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def project_root(payload: dict) -> Path:
    return Path(
        payload.get("workspace", {}).get("project_dir")
        or os.environ.get("CLAUDE_PROJECT_DIR")
        or payload.get("cwd")
        or os.getcwd()
    ).resolve()


def main() -> int:
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw)
    except Exception:
        print("Claude Code")
        return 0

    root = project_root(payload)
    state_path = root / ".dev" / "state" / "context-state.json"
    state = read_json(state_path)

    cw = payload.get("context_window") or {}
    used = cw.get("used_percentage")
    remaining = cw.get("remaining_percentage")

    if used is None:
        print("context: n/a")
        return 0

    try:
        used_float = float(used)
    except Exception:
        print("context: n/a")
        return 0

    bucket = int(used_float // REMIND_STEP) * REMIND_STEP

    state.update({
        "session_id": payload.get("session_id"),
        "transcript_path": payload.get("transcript_path"),
        "project_dir": str(root),
        "threshold": THRESHOLD,
        "remind_step": REMIND_STEP,
        "used_percentage": used_float,
        "remaining_percentage": remaining,
        "current_bucket": bucket,
        "updated_at": utc_now(),
    })

    if used_float >= THRESHOLD:
        state["needs_compact_offer"] = True
        state["offer_bucket"] = bucket
        print(f"⚠ context {used_float:.0f}% — checkpoint suggested")
    else:
        state["needs_compact_offer"] = False
        state["offer_bucket"] = None
        state["last_offered_bucket"] = 0
        print(f"context {used_float:.0f}%")

    write_json(state_path, state)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 4: Run tests**

```bash
python3 -m pytest tests/test_context_statusline.py -v
```

Expected: 2 PASS.

- [ ] **Step 5: Commit**

```bash
git add .claude/hooks/context-statusline.py tests/test_context_statusline.py
git commit -m "feat(hooks): context-statusline writes .dev/state/context-state.json"
```

---

### Task 2.2: `context-statusline.py` hysteresis bucketing

The previous task always sets `needs_compact_offer = True` above threshold. We need bucket hysteresis so the Stop hook only re-offers once per `REMIND_STEP` increment.

**Files:**
- Modify: `.claude/hooks/context-statusline.py`
- Test: `tests/test_context_statusline.py`

- [ ] **Step 1: Append failing tests**

```python
def test_first_crossing_sets_offer(tmp_project: Path, run_hook):
    (tmp_project / ".dev" / "state").mkdir(parents=True)
    run_hook(HOOK, _payload(76.0, tmp_project), tmp_project)
    state = json.loads((tmp_project / ".dev" / "state" / "context-state.json").read_text())
    assert state["needs_compact_offer"] is True
    assert state["offer_bucket"] == 75


def test_does_not_re_offer_same_bucket(tmp_project: Path, run_hook):
    (tmp_project / ".dev" / "state").mkdir(parents=True)
    state_path = tmp_project / ".dev" / "state" / "context-state.json"

    # First sample at 76% triggers an offer.
    run_hook(HOOK, _payload(76.0, tmp_project), tmp_project)
    # Stop hook would set last_offered_bucket = 75 after firing. Simulate that.
    state = json.loads(state_path.read_text())
    state["last_offered_bucket"] = 75
    state["needs_compact_offer"] = False
    state_path.write_text(json.dumps(state), encoding="utf-8")

    # Second statusLine sample still in 75-bucket — must NOT re-set the flag.
    run_hook(HOOK, _payload(78.0, tmp_project), tmp_project)
    state = json.loads(state_path.read_text())
    assert state["needs_compact_offer"] is False, "must not re-offer in same bucket"


def test_re_offers_after_bucket_step(tmp_project: Path, run_hook):
    (tmp_project / ".dev" / "state").mkdir(parents=True)
    state_path = tmp_project / ".dev" / "state" / "context-state.json"

    run_hook(HOOK, _payload(76.0, tmp_project), tmp_project)
    state = json.loads(state_path.read_text())
    state["last_offered_bucket"] = 75
    state["needs_compact_offer"] = False
    state_path.write_text(json.dumps(state), encoding="utf-8")

    # Crosses into 80-bucket — must offer again.
    run_hook(HOOK, _payload(81.0, tmp_project), tmp_project)
    state = json.loads(state_path.read_text())
    assert state["needs_compact_offer"] is True
    assert state["offer_bucket"] == 80
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
python3 -m pytest tests/test_context_statusline.py -v
```

Expected: 2 of the 3 new tests FAIL — `test_does_not_re_offer_same_bucket` is the breaker. (`test_first_crossing_sets_offer` likely already passes.)

- [ ] **Step 3: Apply bucket hysteresis**

In the hook, replace the `if used_float >= THRESHOLD:` branch with:

```python
    previous_last_offered = int(state.get("last_offered_bucket") or 0)

    if used_float >= THRESHOLD:
        if bucket > previous_last_offered:
            state["needs_compact_offer"] = True
            state["offer_bucket"] = bucket
        else:
            state["needs_compact_offer"] = False
            state["offer_bucket"] = previous_last_offered
        print(f"⚠ context {used_float:.0f}% — checkpoint suggested")
    else:
        state["needs_compact_offer"] = False
        state["offer_bucket"] = None
        state["last_offered_bucket"] = 0
        print(f"context {used_float:.0f}%")
```

- [ ] **Step 4: Run tests**

```bash
python3 -m pytest tests/test_context_statusline.py -v
```

Expected: 5 PASS.

- [ ] **Step 5: Commit**

```bash
git add .claude/hooks/context-statusline.py tests/test_context_statusline.py
git commit -m "feat(hooks): hysteresis bucketing in context-statusline"
```

---

### Task 2.3: `offer-manual-compact.py` — Stop hook with `stop_hook_active` guard

**Files:**
- Create: `.claude/hooks/offer-manual-compact.py`
- Test: `tests/test_offer_manual_compact.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_offer_manual_compact.py
import json
from pathlib import Path


HOOK = ".claude/hooks/offer-manual-compact.py"


def _seed_state(project_dir: Path, **overrides) -> Path:
    state_dir = project_dir / ".dev" / "state"
    state_dir.mkdir(parents=True, exist_ok=True)
    state_path = state_dir / "context-state.json"
    base = {
        "needs_compact_offer": True,
        "used_percentage": 76.0,
        "threshold": 75,
        "current_bucket": 75,
        "offer_bucket": 75,
        "last_offered_bucket": 0,
    }
    base.update(overrides)
    state_path.write_text(json.dumps(base), encoding="utf-8")
    return state_path


def test_bails_when_stop_hook_active(tmp_project: Path, run_hook):
    _seed_state(tmp_project)
    payload = {"cwd": str(tmp_project), "stop_hook_active": True}
    result = run_hook(HOOK, payload, tmp_project)
    assert result.returncode == 0
    assert result.stdout == "", "must not emit any decision when stop_hook_active"


def test_no_op_when_no_offer_pending(tmp_project: Path, run_hook):
    _seed_state(tmp_project, needs_compact_offer=False)
    payload = {"cwd": str(tmp_project)}
    result = run_hook(HOOK, payload, tmp_project)
    assert result.returncode == 0
    assert result.stdout == ""


def test_no_op_below_threshold(tmp_project: Path, run_hook):
    _seed_state(tmp_project, used_percentage=40.0)
    payload = {"cwd": str(tmp_project)}
    result = run_hook(HOOK, payload, tmp_project)
    assert result.returncode == 0
    assert result.stdout == ""
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
python3 -m pytest tests/test_offer_manual_compact.py -v
```

Expected: FAIL — hook does not exist.

- [ ] **Step 3: Write the hook (guards only — no decision emission yet)**

`.claude/hooks/offer-manual-compact.py`:

```python
#!/usr/bin/env python3

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def read_json(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def project_root(payload: dict) -> Path:
    return Path(
        os.environ.get("CLAUDE_PROJECT_DIR")
        or payload.get("cwd")
        or os.getcwd()
    ).resolve()


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return 0

    if payload.get("stop_hook_active"):
        return 0

    root = project_root(payload)
    state_path = root / ".dev" / "state" / "context-state.json"
    state = read_json(state_path)

    if not state.get("needs_compact_offer"):
        return 0

    used = float(state.get("used_percentage") or 0)
    threshold = int(state.get("threshold") or 75)
    if used < threshold:
        return 0

    # Decision emission added in next task.
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 4: Run tests**

```bash
python3 -m pytest tests/test_offer_manual_compact.py -v
```

Expected: 3 PASS.

- [ ] **Step 5: Commit**

```bash
git add .claude/hooks/offer-manual-compact.py tests/test_offer_manual_compact.py
git commit -m "feat(hooks): offer-manual-compact guard rails"
```

---

### Task 2.4: `offer-manual-compact.py` — emit `decision:"block"` with verbatim Russian prompt

**Files:**
- Modify: `.claude/hooks/offer-manual-compact.py`
- Test: `tests/test_offer_manual_compact.py`

The Russian prompt is a **verbatim contract** copied from `req-1.md` — character-for-character.

- [ ] **Step 1: Append failing tests**

```python
def test_emits_block_decision(tmp_project: Path, run_hook):
    _seed_state(tmp_project, used_percentage=76.0)
    payload = {"cwd": str(tmp_project)}
    result = run_hook(HOOK, payload, tmp_project)
    assert result.returncode == 0
    out = json.loads(result.stdout)
    assert out["decision"] == "block"
    reason = out["reason"]
    # Verbatim Russian contract from req-1.md
    assert "Контекст уже примерно 76%" in reason
    assert "/checkpoint" in reason
    assert "/compact" in reason
    assert "продолжай без compact" in reason


def test_marks_offer_consumed(tmp_project: Path, run_hook):
    state_path = _seed_state(tmp_project, used_percentage=76.0)
    payload = {"cwd": str(tmp_project)}
    run_hook(HOOK, payload, tmp_project)
    state = json.loads(state_path.read_text())
    assert state["needs_compact_offer"] is False
    assert state["last_offered_bucket"] == 75
    assert "last_offer_at" in state
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
python3 -m pytest tests/test_offer_manual_compact.py -v
```

Expected: 2 FAIL.

- [ ] **Step 3: Replace the trailing comment in `main()` with the decision emission**

In `.claude/hooks/offer-manual-compact.py`, replace `# Decision emission added in next task.` with:

```python
    bucket = int(state.get("offer_bucket") or state.get("current_bucket") or 0)

    state["needs_compact_offer"] = False
    state["last_offered_bucket"] = bucket
    state["last_offer_at"] = utc_now()
    write_json(state_path, state)

    reason = f"""
Context window usage is approximately {used:.0f}%, which crossed the project checkpoint threshold.

Do not run /compact automatically.
Do not create files automatically unless the user approves.

Ask the user in Russian, briefly, with these options:

Контекст уже примерно {used:.0f}%. Лучше сделать checkpoint перед продолжением.

Варианты:
1. `/checkpoint` — сохранить summary и continuation prompt в `.dev`, без compact.
2. `/compact` — вручную compact сейчас; после него hook сохранит compact summary.
3. `продолжай без compact` — продолжить работу как есть.

Wait for the user's decision.
""".strip()

    print(json.dumps({"decision": "block", "reason": reason}, ensure_ascii=False))
    return 0
```

(Note: the original `req-1.md` text says `.development`. Updated to `.dev` per req-2.)

- [ ] **Step 4: Run tests**

```bash
python3 -m pytest tests/test_offer_manual_compact.py -v
```

Expected: 5 PASS.

- [ ] **Step 5: Commit**

```bash
git add .claude/hooks/offer-manual-compact.py tests/test_offer_manual_compact.py
git commit -m "feat(hooks): emit checkpoint/compact decision block at >=75%"
```

---

### Task 2.5: `block-auto-compact.py` — always block

**Files:**
- Create: `.claude/hooks/block-auto-compact.py`
- Test: `tests/test_block_auto_compact.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_block_auto_compact.py
import json
from pathlib import Path


HOOK = ".claude/hooks/block-auto-compact.py"


def test_always_blocks(tmp_project: Path, run_hook):
    result = run_hook(HOOK, {"trigger": "auto"}, tmp_project)
    assert result.returncode == 0
    out = json.loads(result.stdout)
    assert out["decision"] == "block"
    assert "auto-compact" in out["reason"].lower()
```

- [ ] **Step 2: Run test to verify it fails**

```bash
python3 -m pytest tests/test_block_auto_compact.py -v
```

Expected: FAIL.

- [ ] **Step 3: Write the hook**

`.claude/hooks/block-auto-compact.py`:

```python
#!/usr/bin/env python3

import json

print(json.dumps({
    "decision": "block",
    "reason": (
        "Auto-compact is disabled by project policy. "
        "Ask the user whether to run /checkpoint or manual /compact instead."
    )
}))
```

- [ ] **Step 4: Run test**

```bash
python3 -m pytest tests/test_block_auto_compact.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add .claude/hooks/block-auto-compact.py tests/test_block_auto_compact.py
git commit -m "feat(hooks): block-auto-compact safeguard"
```

---

### Task 2.6: `save-compact-handoff.py` — write summary + prompt files

**Files:**
- Create: `.claude/hooks/save-compact-handoff.py`
- Test: `tests/test_save_compact_handoff.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_save_compact_handoff.py
import json
from pathlib import Path


HOOK = ".claude/hooks/save-compact-handoff.py"


def _payload(project_dir: Path, **overrides) -> dict:
    base = {
        "session_id": "abc123",
        "trigger": "manual",
        "compact_summary": "Worked on auth refactor. Next: write tests.",
        "transcript_path": "/tmp/transcript.jsonl",
        "cwd": str(project_dir),
    }
    base.update(overrides)
    return base


def test_writes_summary_and_prompt(tmp_project: Path, run_hook):
    (tmp_project / ".dev" / "handoffs" / "summaries").mkdir(parents=True)
    (tmp_project / ".dev" / "handoffs" / "prompts").mkdir(parents=True)
    (tmp_project / ".dev" / "state").mkdir(parents=True)

    result = run_hook(HOOK, _payload(tmp_project), tmp_project)
    assert result.returncode == 0, result.stderr

    summaries = list((tmp_project / ".dev" / "handoffs" / "summaries").iterdir())
    prompts = list((tmp_project / ".dev" / "handoffs" / "prompts").iterdir())
    assert len(summaries) == 1
    assert len(prompts) == 1

    summary_text = summaries[0].read_text(encoding="utf-8")
    assert "Worked on auth refactor" in summary_text
    assert "manual" in summary_text
```

- [ ] **Step 2: Run test to verify it fails**

```bash
python3 -m pytest tests/test_save_compact_handoff.py -v
```

Expected: FAIL.

- [ ] **Step 3: Write the hook (summary + prompt only)**

`.claude/hooks/save-compact-handoff.py`:

```python
#!/usr/bin/env python3

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path


def safe_slug(value: str, max_len: int = 32) -> str:
    cleaned = "".join(ch if ch.isalnum() or ch in ("-", "_") else "-" for ch in value)
    return cleaned[:max_len].strip("-") or "session"


def project_root(payload: dict) -> Path:
    return Path(
        os.environ.get("CLAUDE_PROJECT_DIR")
        or payload.get("cwd")
        or os.getcwd()
    ).resolve()


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except Exception as exc:
        print(json.dumps({"systemMessage": f"PostCompact parse error: {exc}"}))
        return 0

    root = project_root(payload)
    summaries_dir = root / ".dev" / "handoffs" / "summaries"
    prompts_dir = root / ".dev" / "handoffs" / "prompts"
    state_dir = root / ".dev" / "state"
    for d in (summaries_dir, prompts_dir, state_dir):
        d.mkdir(parents=True, exist_ok=True)

    session_id = safe_slug(payload.get("session_id", "session"))
    trigger = payload.get("trigger", "unknown")
    compact_summary = payload.get("compact_summary", "").strip()
    transcript_path = payload.get("transcript_path", "")

    now = datetime.now(timezone.utc)
    stamp = now.strftime("%Y%m%d-%H%M%S")
    base_name = f"{stamp}-{trigger}-{session_id}"
    summary_path = summaries_dir / f"{base_name}.md"
    prompt_path = prompts_dir / f"{base_name}.md"

    summary_md = f"""# Claude Code compact summary

Generated: {now.isoformat()}
Trigger: {trigger}
Session: {payload.get("session_id", "")}
Transcript: {transcript_path}

## Summary

{compact_summary}

## Notes

This summary was generated after a manual compact.
Repository state is authoritative.
"""

    continuation_prompt = f"""Continue this Claude Code session from the saved handoff.

First read:

@.dev/handoffs/summaries/{summary_path.name}

Then continue the latest unfinished task.

Rules:
1. Treat repository state as authoritative.
2. Do not redo broad discovery unless the summary is insufficient.
3. Before making changes, briefly restate the current objective, constraints, files involved, and next concrete action.
4. Continue implementation from the current repo state.
"""

    summary_path.write_text(summary_md, encoding="utf-8")
    prompt_path.write_text(continuation_prompt, encoding="utf-8")

    print(json.dumps({
        "systemMessage": (
            f"Saved compact handoff: "
            f"{summary_path.relative_to(root)} and {prompt_path.relative_to(root)}"
        )
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 4: Run test**

```bash
python3 -m pytest tests/test_save_compact_handoff.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add .claude/hooks/save-compact-handoff.py tests/test_save_compact_handoff.py
git commit -m "feat(hooks): save-compact-handoff writes summary and prompt"
```

---

### Task 2.7: `save-compact-handoff.py` — update `latest-*` mirrors and reset offer state

**Files:**
- Modify: `.claude/hooks/save-compact-handoff.py`
- Test: `tests/test_save_compact_handoff.py`

- [ ] **Step 1: Append failing tests**

```python
def test_updates_latest_mirrors(tmp_project: Path, run_hook):
    (tmp_project / ".dev" / "handoffs" / "summaries").mkdir(parents=True)
    (tmp_project / ".dev" / "handoffs" / "prompts").mkdir(parents=True)
    (tmp_project / ".dev" / "state").mkdir(parents=True)

    run_hook(HOOK, _payload(tmp_project), tmp_project)

    dev = tmp_project / ".dev"
    assert (dev / "latest-summary.md").exists()
    assert (dev / "latest-prompt.md").exists()
    handoff = json.loads((dev / "state" / "latest-handoff.json").read_text())
    assert handoff["trigger"] == "manual"
    assert handoff["session_id"] == "abc123"


def test_resets_compact_offer_state(tmp_project: Path, run_hook):
    state = tmp_project / ".dev" / "state"
    state.mkdir(parents=True)
    (state / "context-state.json").write_text(json.dumps({
        "needs_compact_offer": True,
        "last_offered_bucket": 75,
    }), encoding="utf-8")
    (tmp_project / ".dev" / "handoffs" / "summaries").mkdir(parents=True)
    (tmp_project / ".dev" / "handoffs" / "prompts").mkdir(parents=True)

    run_hook(HOOK, _payload(tmp_project), tmp_project)

    cs = json.loads((state / "context-state.json").read_text())
    assert cs["needs_compact_offer"] is False
    assert cs["last_offered_bucket"] == 0
    assert "last_compact_at" in cs
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
python3 -m pytest tests/test_save_compact_handoff.py -v
```

Expected: 2 FAIL.

- [ ] **Step 3: Extend the hook**

After `prompt_path.write_text(...)` and before the `print(...)`:

```python
    (root / ".dev" / "latest-summary.md").write_text(summary_md, encoding="utf-8")
    (root / ".dev" / "latest-prompt.md").write_text(continuation_prompt, encoding="utf-8")

    metadata = {
        "generated_at": now.isoformat(),
        "trigger": trigger,
        "session_id": payload.get("session_id"),
        "summary_path": str(summary_path.relative_to(root)),
        "prompt_path": str(prompt_path.relative_to(root)),
        "transcript_path": transcript_path,
    }
    (state_dir / "latest-handoff.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    state_path = state_dir / "context-state.json"
    if state_path.exists():
        try:
            cs = json.loads(state_path.read_text(encoding="utf-8"))
        except Exception:
            cs = {}
    else:
        cs = {}
    cs.update({
        "needs_compact_offer": False,
        "last_offered_bucket": 0,
        "last_compact_at": now.isoformat(),
        "last_compact_summary_path": str(summary_path.relative_to(root)),
    })
    state_path.write_text(json.dumps(cs, ensure_ascii=False, indent=2), encoding="utf-8")
```

- [ ] **Step 4: Run tests**

```bash
python3 -m pytest tests/test_save_compact_handoff.py -v
```

Expected: 3 PASS.

- [ ] **Step 5: Commit**

```bash
git add .claude/hooks/save-compact-handoff.py tests/test_save_compact_handoff.py
git commit -m "feat(hooks): save-compact-handoff updates latest-* and resets offer state"
```

---

### Task 2.8: `inject-latest-handoff.py` — print injection text with truncation

**Files:**
- Create: `.claude/hooks/inject-latest-handoff.py`
- Test: `tests/test_inject_latest_handoff.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_inject_latest_handoff.py
from pathlib import Path


HOOK = ".claude/hooks/inject-latest-handoff.py"


def test_no_op_when_no_handoff(tmp_project: Path, run_hook):
    result = run_hook(HOOK, {"cwd": str(tmp_project)}, tmp_project)
    assert result.returncode == 0
    assert result.stdout == ""


def test_prints_injection_when_handoff_exists(tmp_project: Path, run_hook):
    dev = tmp_project / ".dev"
    dev.mkdir()
    (dev / "latest-summary.md").write_text("SUMMARY-CONTENT", encoding="utf-8")
    (dev / "latest-prompt.md").write_text("PROMPT-CONTENT", encoding="utf-8")

    result = run_hook(HOOK, {"cwd": str(tmp_project)}, tmp_project)
    assert result.returncode == 0
    assert "SUMMARY-CONTENT" in result.stdout
    assert "PROMPT-CONTENT" in result.stdout
    assert "Auto-injected development handoff" in result.stdout


def test_truncates_oversized_summary(tmp_project: Path, run_hook):
    dev = tmp_project / ".dev"
    dev.mkdir()
    big = "X" * 20000
    (dev / "latest-summary.md").write_text(big, encoding="utf-8")
    (dev / "latest-prompt.md").write_text("p", encoding="utf-8")

    result = run_hook(HOOK, {"cwd": str(tmp_project)}, tmp_project)
    assert "[Truncated by handoff injector]" in result.stdout
    assert result.stdout.count("X") < 20000
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
python3 -m pytest tests/test_inject_latest_handoff.py -v
```

Expected: FAIL.

- [ ] **Step 3: Write the hook**

`.claude/hooks/inject-latest-handoff.py`:

```python
#!/usr/bin/env python3

import json
import os
import sys
from pathlib import Path


MAX_SUMMARY_CHARS = 8000
MAX_PROMPT_CHARS = 4000


def project_root(payload: dict) -> Path:
    return Path(
        os.environ.get("CLAUDE_PROJECT_DIR")
        or payload.get("cwd")
        or os.getcwd()
    ).resolve()


def read_limited(path: Path, limit: int) -> str:
    if not path.exists():
        return ""
    text = path.read_text(encoding="utf-8", errors="replace")
    if len(text) <= limit:
        return text
    return text[:limit] + "\n\n[Truncated by handoff injector]\n"


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        payload = {}

    root = project_root(payload)
    dev = root / ".dev"
    summary_path = dev / "latest-summary.md"
    prompt_path = dev / "latest-prompt.md"

    if not summary_path.exists() and not prompt_path.exists():
        return 0

    summary = read_limited(summary_path, MAX_SUMMARY_CHARS)
    prompt = read_limited(prompt_path, MAX_PROMPT_CHARS)

    print(f"""# Auto-injected development handoff

A previous Claude Code context checkpoint exists in `.dev`.

## Latest summary

{summary}

## Continuation prompt

{prompt}

Use this handoff to continue efficiently. Treat repository state as authoritative.
""")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 4: Run tests**

```bash
python3 -m pytest tests/test_inject_latest_handoff.py -v
```

Expected: 3 PASS.

- [ ] **Step 5: Commit**

```bash
git add .claude/hooks/inject-latest-handoff.py tests/test_inject_latest_handoff.py
git commit -m "feat(hooks): inject-latest-handoff context injection on resume/clear/compact"
```

---

### Task 2.9: `dev-checkpoint` SKILL.md

**Files:**
- Create: `.claude/skills/dev-checkpoint/SKILL.md`

- [ ] **Step 1: Write the file**

````markdown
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

Write:

- `.dev/handoffs/summaries/<UTC timestamp>-manual-checkpoint.md`
- `.dev/handoffs/prompts/<UTC timestamp>-manual-checkpoint.md`
- `.dev/state/latest-handoff.json`

Also update:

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
````

- [ ] **Step 2: Run frontmatter validation**

```bash
python3 -m pytest tests/test_skills_frontmatter.py -v
```

Expected: 7 PASS (now including dev-checkpoint with `disable-model-invocation: true`).

- [ ] **Step 3: Commit**

```bash
git add .claude/skills/dev-checkpoint/SKILL.md
git commit -m "feat(skills): dev-checkpoint manual handoff"
```

---

### Task 2.10: Extend `settings.json` with full hook + statusLine + DISABLE_AUTO_COMPACT

**Files:**
- Modify: `.claude/settings.json`

- [ ] **Step 1: Replace contents of `.claude/settings.json`**

```json
{
  "$schema": "https://json.schemastore.org/claude-code-settings.json",
  "env": {
    "DISABLE_AUTO_COMPACT": "1"
  },
  "statusLine": {
    "type": "command",
    "command": "python3 -c 'import json,sys,subprocess,os; data=sys.stdin.read(); project=json.loads(data).get(\"workspace\",{}).get(\"project_dir\") or os.getcwd(); subprocess.run([\"python3\", os.path.join(project,\".claude/hooks/context-statusline.py\")], input=data, text=True)'"
  },
  "hooks": {
    "SessionStart": [
      {
        "matcher": "startup|resume|clear|compact",
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"$CLAUDE_PROJECT_DIR/.claude/hooks/ensure-dev-workspace.py\"",
            "timeout": 5
          }
        ]
      },
      {
        "matcher": "compact|clear|resume",
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"$CLAUDE_PROJECT_DIR/.claude/hooks/inject-latest-handoff.py\"",
            "timeout": 5
          }
        ]
      }
    ],
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"$CLAUDE_PROJECT_DIR/.claude/hooks/offer-manual-compact.py\"",
            "timeout": 5
          }
        ]
      }
    ],
    "PreCompact": [
      {
        "matcher": "auto",
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"$CLAUDE_PROJECT_DIR/.claude/hooks/block-auto-compact.py\"",
            "timeout": 5
          }
        ]
      }
    ],
    "PostCompact": [
      {
        "matcher": "manual",
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"$CLAUDE_PROJECT_DIR/.claude/hooks/save-compact-handoff.py\"",
            "timeout": 10
          }
        ]
      }
    ]
  }
}
```

- [ ] **Step 2: Validate JSON parses**

```bash
python3 -c "import json; json.load(open('.claude/settings.json'))"
```

Expected: no output, exit 0.

- [ ] **Step 3: Commit**

```bash
git add .claude/settings.json
git commit -m "feat(settings): wire all hooks, statusLine, DISABLE_AUTO_COMPACT"
```

---

# Phase 3 — End-to-end smoke test and docs

### Task 3.1: End-to-end fixture script

A single test that runs the realistic lifecycle in a fake project: SessionStart → high-context statusLine → Stop → manual compact → PostCompact → SessionStart-resume injection.

**Files:**
- Create: `tests/test_end_to_end.py`

- [ ] **Step 1: Write the test**

```python
# tests/test_end_to_end.py
import json
from pathlib import Path


ENSURE = ".claude/hooks/ensure-dev-workspace.py"
STATUSLINE = ".claude/hooks/context-statusline.py"
STOP = ".claude/hooks/offer-manual-compact.py"
SAVE = ".claude/hooks/save-compact-handoff.py"
INJECT = ".claude/hooks/inject-latest-handoff.py"


def test_full_lifecycle(tmp_project: Path, run_hook):
    # 1. SessionStart: workspace exists.
    run_hook(ENSURE, {"cwd": str(tmp_project)}, tmp_project)
    assert (tmp_project / ".dev" / "state").is_dir()
    assert ".dev/" in (tmp_project / ".gitignore").read_text(encoding="utf-8").splitlines()

    # 2. statusLine at 78% writes state with offer flag.
    run_hook(STATUSLINE, {
        "session_id": "s1",
        "workspace": {"project_dir": str(tmp_project)},
        "context_window": {"used_percentage": 78.0, "remaining_percentage": 22.0},
    }, tmp_project)
    state = json.loads((tmp_project / ".dev" / "state" / "context-state.json").read_text())
    assert state["needs_compact_offer"] is True

    # 3. Stop: emits decision block in Russian, marks offer consumed.
    result = run_hook(STOP, {"cwd": str(tmp_project)}, tmp_project)
    out = json.loads(result.stdout)
    assert out["decision"] == "block"
    assert "Контекст" in out["reason"]

    # 4. User runs /compact manually. PostCompact hook fires.
    run_hook(SAVE, {
        "session_id": "s1",
        "trigger": "manual",
        "compact_summary": "Refactored auth. Next: tests.",
        "transcript_path": "/tmp/t.jsonl",
        "cwd": str(tmp_project),
    }, tmp_project)
    assert (tmp_project / ".dev" / "latest-summary.md").exists()
    cs = json.loads((tmp_project / ".dev" / "state" / "context-state.json").read_text())
    assert cs["needs_compact_offer"] is False
    assert cs["last_offered_bucket"] == 0

    # 5. SessionStart matcher=compact: injection prints latest summary/prompt.
    inj = run_hook(INJECT, {"cwd": str(tmp_project)}, tmp_project)
    assert "Refactored auth" in inj.stdout
```

- [ ] **Step 2: Run all tests**

```bash
python3 -m pytest -v
```

Expected: all tests PASS (including the new lifecycle test).

- [ ] **Step 3: Commit**

```bash
git add tests/test_end_to_end.py
git commit -m "test: end-to-end lifecycle smoke"
```

---

### Task 3.2: Project README

**Files:**
- Modify: `README.md`

- [ ] **Step 1: Replace `README.md`**

````markdown
# dev-compact-skills

A reusable Claude Code bundle that ships:

1. A `.dev/` local workspace standard for handoffs, research, reviews, logs, scratch, and Playwright artifacts.
2. A semi-automatic compact flow that **disables auto-compact** and offers the user a checkpoint at ≥75% context.

## What's in the bundle

| Path | Purpose |
|---|---|
| `.claude/settings.json` | `DISABLE_AUTO_COMPACT=1`, statusLine, hooks for SessionStart/Stop/PreCompact/PostCompact. |
| `.claude/hooks/ensure-dev-workspace.py` | Idempotently create `.dev/` and patch `.gitignore` on session start. |
| `.claude/hooks/context-statusline.py` | Track context %, write state, set offer flag at threshold. |
| `.claude/hooks/offer-manual-compact.py` | Stop hook: ask the user (in Russian) to choose `/checkpoint`, `/compact`, or "продолжай". |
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
python3 -m pip install -r requirements-dev.txt
python3 -m pytest
```

## Configure thresholds

Environment variables read by `context-statusline.py`:

- `CLAUDE_HANDOFF_THRESHOLD` — percentage at which to offer checkpoint (default `75`).
- `CLAUDE_HANDOFF_REMIND_STEP` — bucket size for re-offering (default `5`).

## Spec

See `.dev/req-1.md` and `.dev/req-2.md`. When they conflict, req-2 wins.
````

- [ ] **Step 2: Commit**

```bash
git add README.md
git commit -m "docs: project README"
```

---

## Self-Review

**1. Spec coverage check (against `.dev/req-2.md`):**

| Spec section | Implemented in |
|---|---|
| §2 `.dev` directory tree | T1.1 (DEV_DIRS list) |
| §4 `.gitignore` lines | T1.2 |
| §5 dev-workspace skill | T1.4 |
| §5 dev-init skill | T1.5 |
| §5 dev-checkpoint skill | T2.9 |
| §5 dev-research skill | T1.6 |
| §5 dev-review skill | T1.7 |
| §5 dev-artifact skill | T1.8 |
| §5 dev-clean skill | T1.9 |
| §6.A SessionStart `ensure-dev-workspace` | T1.1–1.3 |
| §6.B status-line hook (75% sensor) | T2.1–2.2 |
| §6.B `Stop` hook (offer at threshold) | T2.3–2.4 |
| §6.B `PreCompact` block-auto | T2.5 |
| §6.C `PostCompact` save handoff | T2.6–2.7 |
| §6 SessionStart `inject-latest-handoff` | T2.8 |
| §7 settings.json wiring | T1.11 (partial) + T2.10 (full) |

`pre-commit` git hook from req-2.md §4 (`.githooks/pre-commit`) is intentionally **out of scope** — the spec marks it optional ("Если хочется жёстко защититься"); the `.gitignore` line is sufficient defense.

**2. Placeholder scan:** All "implementation" steps include the actual code. All test steps include real assertions. No "TBD"/"similar to"/"add error handling" appearances. ✓

**3. Type/name consistency:**
- State keys used in tests match those written by the hook: `needs_compact_offer`, `used_percentage`, `threshold`, `current_bucket`, `offer_bucket`, `last_offered_bucket`, `last_offer_at`, `last_compact_at`, `last_compact_summary_path`. ✓
- File paths consistent: `.dev/state/context-state.json`, `.dev/state/latest-handoff.json`, `.dev/handoffs/summaries/`, `.dev/handoffs/prompts/`, `.dev/latest-summary.md`, `.dev/latest-prompt.md`. ✓
- Frontmatter `disable-model-invocation: true` set on the same skills the test parametrizes (`dev-init`, `dev-checkpoint`, `dev-clean`). ✓

---

## Notes for the executor

- **Run `chmod +x .claude/hooks/*.py` is unnecessary** — the settings.json invokes them via `python3 ...path`, not by execution bit. Don't add a chmod step.
- **Don't trust `req-1.md`'s `.development/` paths** anywhere. Every path you write should live under `.dev/`.
- **Keep the Russian offer text byte-identical** between the hook and the test (`Контекст уже примерно {used:.0f}%`, etc.).
- **The statusLine env var inheritance is fragile** — the `python3 -c '...'` shim in settings.json reads stdin once and forwards it to the hook. If you find yourself wanting to "simplify" this, don't — Claude Code's statusLine command receives JSON on stdin and the hook needs the same JSON.
