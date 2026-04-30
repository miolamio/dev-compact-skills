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


def test_does_not_double_append_when_existing_line_has_trailing_whitespace(
    tmp_project: Path, run_hook
):
    gi = tmp_project / ".gitignore"
    gi.write_text(".dev/   \n", encoding="utf-8")

    result = run_hook(HOOK, {"cwd": str(tmp_project)}, tmp_project)
    assert result.returncode == 0, result.stderr

    stripped = [line.strip() for line in gi.read_text(encoding="utf-8").splitlines()]
    assert stripped.count(".dev/") == 1


def test_idempotent_on_second_run(tmp_project: Path, run_hook):
    run_hook(HOOK, {"cwd": str(tmp_project)}, tmp_project)
    first = (tmp_project / ".gitignore").read_text(encoding="utf-8")
    run_hook(HOOK, {"cwd": str(tmp_project)}, tmp_project)
    second = (tmp_project / ".gitignore").read_text(encoding="utf-8")
    assert first == second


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
    assert json.loads(index.read_text(encoding="utf-8")) == {}
