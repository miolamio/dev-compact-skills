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
