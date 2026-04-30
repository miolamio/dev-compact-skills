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


GITIGNORE_LINES = [
    ".dev/",
    ".development/",
    "playwright-report/",
    "test-results/",
    "blob-report/",
]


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


def patch_gitignore(root: Path) -> None:
    path = root / ".gitignore"
    existing = path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""
    existing_lines = {line.strip() for line in existing.splitlines()}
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


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        payload = {}

    root = project_root(payload)
    for rel in DEV_DIRS:
        (root / rel).mkdir(parents=True, exist_ok=True)
    patch_gitignore(root)

    readme = root / ".dev" / "README.md"
    if not readme.exists():
        readme.write_text(README, encoding="utf-8")

    index = root / ".dev" / "state" / "index.json"
    if not index.exists():
        index.write_text("{}\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
