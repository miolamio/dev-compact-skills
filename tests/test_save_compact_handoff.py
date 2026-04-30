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
