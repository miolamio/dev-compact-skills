from pathlib import Path


HOOK = ".claude/hooks/inject-latest-handoff.py"


def test_no_op_when_no_handoff(tmp_project: Path, run_hook):
    result = run_hook(HOOK, {"cwd": str(tmp_project)}, tmp_project)
    assert result.returncode == 0
    assert result.stdout == ""


def test_prints_injection_when_handoff_exists(tmp_project: Path, run_hook):
    dev = tmp_project / ".dev"
    dev.mkdir()
    (dev / "latest-summary.md").write_text("SUMMARY-CONTENT", encoding="utf-8")
    (dev / "latest-prompt.md").write_text("PROMPT-CONTENT", encoding="utf-8")

    result = run_hook(HOOK, {"cwd": str(tmp_project)}, tmp_project)
    assert result.returncode == 0
    assert "SUMMARY-CONTENT" in result.stdout
    assert "PROMPT-CONTENT" in result.stdout
    assert "Auto-injected development handoff" in result.stdout


def test_truncates_oversized_summary(tmp_project: Path, run_hook):
    dev = tmp_project / ".dev"
    dev.mkdir()
    big = "X" * 20000
    (dev / "latest-summary.md").write_text(big, encoding="utf-8")
    (dev / "latest-prompt.md").write_text("p", encoding="utf-8")

    result = run_hook(HOOK, {"cwd": str(tmp_project)}, tmp_project)
    assert "[Truncated by handoff injector]" in result.stdout
    assert result.stdout.count("X") < 20000
