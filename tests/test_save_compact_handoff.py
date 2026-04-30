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
