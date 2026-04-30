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


def test_emits_block_decision(tmp_project: Path, run_hook):
    _seed_state(tmp_project, used_percentage=76.0)
    payload = {"cwd": str(tmp_project)}
    result = run_hook(HOOK, payload, tmp_project)
    assert result.returncode == 0
    out = json.loads(result.stdout)
    assert out["decision"] == "block"
    reason = out["reason"]
    # Verbatim Russian contract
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
