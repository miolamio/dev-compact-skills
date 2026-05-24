import json
from pathlib import Path


HOOK = ".claude/hooks/offer-manual-compact.py"


def _seed_state(project_dir: Path, **overrides) -> Path:
    state_dir = project_dir / ".dev" / "state"
    state_dir.mkdir(parents=True, exist_ok=True)
    state_path = state_dir / "context-state.json"
    base = {
        "needs_compact_offer": True,
        "used_percentage": 26.0,
        "remaining_percentage": 74.0,
        "soft_threshold": 25,
        "hard_threshold": 30,
        "current_bucket": 25,
        "offer_bucket": 25,
        "offer_level": "soft",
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


def test_no_op_below_soft_threshold(tmp_project: Path, run_hook):
    _seed_state(tmp_project, used_percentage=20.0, offer_level=None)
    payload = {"cwd": str(tmp_project)}
    result = run_hook(HOOK, payload, tmp_project)
    assert result.returncode == 0
    assert result.stdout == ""


def test_emits_soft_block(tmp_project: Path, run_hook):
    _seed_state(tmp_project, used_percentage=27.0, remaining_percentage=73.0, offer_level="soft", offer_bucket=25)
    payload = {"cwd": str(tmp_project)}
    result = run_hook(HOOK, payload, tmp_project)
    assert result.returncode == 0
    out = json.loads(result.stdout)
    assert out["decision"] == "block"
    reason = out["reason"]
    assert "27% used" in reason
    assert "73% remaining" in reason
    assert "/dev-checkpoint" in reason
    assert "/compact" in reason
    assert "continue without compact" in reason
    assert "hard threshold" not in reason


def test_emits_hard_block(tmp_project: Path, run_hook):
    _seed_state(tmp_project, used_percentage=32.0, remaining_percentage=68.0, offer_level="hard", offer_bucket=30, current_bucket=30)
    payload = {"cwd": str(tmp_project)}
    result = run_hook(HOOK, payload, tmp_project)
    assert result.returncode == 0
    out = json.loads(result.stdout)
    assert out["decision"] == "block"
    reason = out["reason"]
    assert "32% used" in reason
    assert "hard threshold reached" in reason
    assert "/dev-checkpoint" in reason
    assert "/compact" in reason
    assert 'Do not offer "continue without compact"' in reason


def test_marks_offer_consumed(tmp_project: Path, run_hook):
    state_path = _seed_state(tmp_project, used_percentage=26.0, offer_bucket=25)
    payload = {"cwd": str(tmp_project)}
    run_hook(HOOK, payload, tmp_project)
    state = json.loads(state_path.read_text())
    assert state["needs_compact_offer"] is False
    assert state["offer_level"] is None
    assert state["last_offered_bucket"] == 25
    assert "last_offer_at" in state
