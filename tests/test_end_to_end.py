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

    # 2. statusLine at 27% (soft) writes state with offer flag.
    run_hook(STATUSLINE, {
        "session_id": "s1",
        "workspace": {"project_dir": str(tmp_project)},
        "context_window": {"used_percentage": 27.0, "remaining_percentage": 73.0},
    }, tmp_project)
    state = json.loads((tmp_project / ".dev" / "state" / "context-state.json").read_text())
    assert state["needs_compact_offer"] is True
    assert state["offer_level"] == "soft"

    # 3. Stop: emits soft block decision, marks offer consumed.
    result = run_hook(STOP, {"cwd": str(tmp_project)}, tmp_project)
    out = json.loads(result.stdout)
    assert out["decision"] == "block"
    assert "checkpoint" in out["reason"].lower()
    assert "continue without compact" in out["reason"]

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
