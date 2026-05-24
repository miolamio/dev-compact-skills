import json
from pathlib import Path


HOOK = ".claude/hooks/context-statusline.py"


def _payload(used: float | None, project_dir: Path, remaining: float | None = None) -> dict:
    body = {
        "session_id": "sess-1",
        "transcript_path": "/tmp/t.jsonl",
        "workspace": {"project_dir": str(project_dir)},
        "cwd": str(project_dir),
    }
    cw: dict = {}
    if used is not None:
        cw["used_percentage"] = used
        cw["remaining_percentage"] = 100 - used if remaining is None else remaining
    elif remaining is not None:
        cw["remaining_percentage"] = remaining
    if cw:
        body["context_window"] = cw
    return body


def test_writes_state_below_soft(tmp_project: Path, run_hook):
    (tmp_project / ".dev" / "state").mkdir(parents=True)
    result = run_hook(HOOK, _payload(20.0, tmp_project), tmp_project)
    assert result.returncode == 0, result.stderr
    assert "80%" in result.stdout
    assert "checkpoint" not in result.stdout
    state = json.loads((tmp_project / ".dev" / "state" / "context-state.json").read_text())
    assert state["used_percentage"] == 20.0
    assert state["needs_compact_offer"] is False
    assert state["offer_level"] is None
    assert state["soft_threshold"] == 25
    assert state["hard_threshold"] == 30


def test_no_context_window_in_payload(tmp_project: Path, run_hook):
    (tmp_project / ".dev" / "state").mkdir(parents=True)
    result = run_hook(HOOK, _payload(None, tmp_project), tmp_project)
    assert result.returncode == 0
    assert "n/a" in result.stdout


def test_remaining_only_payload_falls_back(tmp_project: Path, run_hook):
    (tmp_project / ".dev" / "state").mkdir(parents=True)
    payload = _payload(None, tmp_project, remaining=72.0)
    result = run_hook(HOOK, payload, tmp_project)
    assert result.returncode == 0
    state = json.loads((tmp_project / ".dev" / "state" / "context-state.json").read_text())
    assert state["used_percentage"] == 28.0
    assert state["offer_level"] == "soft"


def test_first_crossing_soft_sets_offer(tmp_project: Path, run_hook):
    (tmp_project / ".dev" / "state").mkdir(parents=True)
    result = run_hook(HOOK, _payload(26.0, tmp_project), tmp_project)
    state = json.loads((tmp_project / ".dev" / "state" / "context-state.json").read_text())
    assert state["needs_compact_offer"] is True
    assert state["offer_level"] == "soft"
    assert state["offer_bucket"] == 25
    assert "checkpoint suggested" in result.stdout


def test_first_crossing_hard_sets_offer(tmp_project: Path, run_hook):
    (tmp_project / ".dev" / "state").mkdir(parents=True)
    result = run_hook(HOOK, _payload(31.0, tmp_project), tmp_project)
    state = json.loads((tmp_project / ".dev" / "state" / "context-state.json").read_text())
    assert state["needs_compact_offer"] is True
    assert state["offer_level"] == "hard"
    assert state["offer_bucket"] == 30
    assert "checkpoint required" in result.stdout


def test_does_not_re_offer_same_bucket(tmp_project: Path, run_hook):
    (tmp_project / ".dev" / "state").mkdir(parents=True)
    state_path = tmp_project / ".dev" / "state" / "context-state.json"

    run_hook(HOOK, _payload(26.0, tmp_project), tmp_project)
    state = json.loads(state_path.read_text())
    state["last_offered_bucket"] = 25
    state["needs_compact_offer"] = False
    state_path.write_text(json.dumps(state), encoding="utf-8")

    run_hook(HOOK, _payload(28.0, tmp_project), tmp_project)
    state = json.loads(state_path.read_text())
    assert state["needs_compact_offer"] is False, "must not re-offer in same bucket"


def test_escalates_soft_to_hard_in_next_bucket(tmp_project: Path, run_hook):
    (tmp_project / ".dev" / "state").mkdir(parents=True)
    state_path = tmp_project / ".dev" / "state" / "context-state.json"

    run_hook(HOOK, _payload(26.0, tmp_project), tmp_project)
    state = json.loads(state_path.read_text())
    state["last_offered_bucket"] = 25
    state["needs_compact_offer"] = False
    state_path.write_text(json.dumps(state), encoding="utf-8")

    run_hook(HOOK, _payload(31.0, tmp_project), tmp_project)
    state = json.loads(state_path.read_text())
    assert state["needs_compact_offer"] is True
    assert state["offer_level"] == "hard"
    assert state["offer_bucket"] == 30


def test_re_offers_in_subsequent_hard_bucket(tmp_project: Path, run_hook):
    (tmp_project / ".dev" / "state").mkdir(parents=True)
    state_path = tmp_project / ".dev" / "state" / "context-state.json"

    run_hook(HOOK, _payload(31.0, tmp_project), tmp_project)
    state = json.loads(state_path.read_text())
    state["last_offered_bucket"] = 30
    state["needs_compact_offer"] = False
    state_path.write_text(json.dumps(state), encoding="utf-8")

    run_hook(HOOK, _payload(36.0, tmp_project), tmp_project)
    state = json.loads(state_path.read_text())
    assert state["needs_compact_offer"] is True
    assert state["offer_level"] == "hard"
    assert state["offer_bucket"] == 35


def test_garbage_env_thresholds_fall_back_to_defaults(tmp_project: Path, run_hook):
    (tmp_project / ".dev" / "state").mkdir(parents=True)
    bad_env = {
        "CLAUDE_HANDOFF_SOFT_THRESHOLD": "abc",
        "CLAUDE_HANDOFF_HARD_THRESHOLD": "",
        "CLAUDE_HANDOFF_REMIND_STEP": "0",
    }
    result = run_hook(HOOK, _payload(26.0, tmp_project), tmp_project, extra_env=bad_env)
    assert result.returncode == 0, result.stderr
    state = json.loads((tmp_project / ".dev" / "state" / "context-state.json").read_text())
    assert state["soft_threshold"] == 25
    assert state["hard_threshold"] == 30
    assert state["remind_step"] == 5
    assert state["offer_level"] == "soft"


def test_inverted_env_thresholds_fall_back_to_defaults(tmp_project: Path, run_hook):
    (tmp_project / ".dev" / "state").mkdir(parents=True)
    bad_env = {
        "CLAUDE_HANDOFF_SOFT_THRESHOLD": "40",
        "CLAUDE_HANDOFF_HARD_THRESHOLD": "20",
    }
    result = run_hook(HOOK, _payload(26.0, tmp_project), tmp_project, extra_env=bad_env)
    assert result.returncode == 0, result.stderr
    state = json.loads((tmp_project / ".dev" / "state" / "context-state.json").read_text())
    assert state["soft_threshold"] == 25
    assert state["hard_threshold"] == 30
