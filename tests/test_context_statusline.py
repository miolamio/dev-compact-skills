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
