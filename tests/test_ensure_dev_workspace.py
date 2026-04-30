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
