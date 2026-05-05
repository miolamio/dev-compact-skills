import json
import subprocess
import sys
from pathlib import Path


REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / ".claude" / "scripts" / "configure-thresholds.py"


def _run(*args, project_dir=None, home=None):
    env = {"PATH": "/usr/bin:/bin"}
    if home is not None:
        env["HOME"] = str(home)
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        env=env,
        cwd=str(project_dir or REPO),
        timeout=10,
    )


def test_show_defaults_when_unset(tmp_path):
    result = _run("--show", "--scope", "global", home=tmp_path)
    assert result.returncode == 0, result.stderr
    assert "default 25" in result.stdout
    assert "default 30" in result.stdout
    assert "default 5" in result.stdout


def test_set_soft_and_hard_global(tmp_path):
    result = _run("--soft", "20", "--hard", "28", "--scope", "global", home=tmp_path)
    assert result.returncode == 0, result.stderr
    settings = json.loads((tmp_path / ".claude" / "settings.json").read_text())
    assert settings["env"]["CLAUDE_HANDOFF_SOFT_THRESHOLD"] == "20"
    assert settings["env"]["CLAUDE_HANDOFF_HARD_THRESHOLD"] == "28"


def test_set_step_only(tmp_path):
    result = _run("--step", "10", "--scope", "global", home=tmp_path)
    assert result.returncode == 0, result.stderr
    settings = json.loads((tmp_path / ".claude" / "settings.json").read_text())
    assert settings["env"]["CLAUDE_HANDOFF_REMIND_STEP"] == "10"


def test_validation_soft_must_be_less_than_hard(tmp_path):
    result = _run("--soft", "30", "--hard", "25", "--scope", "global", home=tmp_path)
    assert result.returncode != 0
    assert "must be <" in result.stderr


def test_validation_step_min(tmp_path):
    result = _run("--step", "0", "--scope", "global", home=tmp_path)
    assert result.returncode != 0
    assert "step" in result.stderr.lower()


def test_reset_removes_keys(tmp_path):
    _run("--soft", "20", "--hard", "28", "--step", "5", "--scope", "global", home=tmp_path)
    result = _run("--reset", "--scope", "global", home=tmp_path)
    assert result.returncode == 0, result.stderr
    settings = json.loads((tmp_path / ".claude" / "settings.json").read_text())
    env = settings.get("env", {})
    assert "CLAUDE_HANDOFF_SOFT_THRESHOLD" not in env
    assert "CLAUDE_HANDOFF_HARD_THRESHOLD" not in env
    assert "CLAUDE_HANDOFF_REMIND_STEP" not in env


def test_project_scope(tmp_path):
    (tmp_path / ".claude").mkdir()
    result = _run("--soft", "15", "--hard", "22", "--scope", "project", project_dir=tmp_path)
    assert result.returncode == 0, result.stderr
    settings = json.loads((tmp_path / ".claude" / "settings.json").read_text())
    assert settings["env"]["CLAUDE_HANDOFF_SOFT_THRESHOLD"] == "15"
    assert settings["env"]["CLAUDE_HANDOFF_HARD_THRESHOLD"] == "22"


def test_no_args_errors(tmp_path):
    result = _run("--scope", "global", home=tmp_path)
    assert result.returncode != 0
    assert "provide" in result.stderr.lower()


def test_preserves_unrelated_env_keys(tmp_path):
    settings_path = tmp_path / ".claude" / "settings.json"
    settings_path.parent.mkdir(parents=True)
    settings_path.write_text(json.dumps({"env": {"OTHER_KEY": "preserved"}, "permissions": {"allow": ["X"]}}))

    result = _run("--soft", "20", "--hard", "28", "--scope", "global", home=tmp_path)
    assert result.returncode == 0, result.stderr

    data = json.loads(settings_path.read_text())
    assert data["env"]["OTHER_KEY"] == "preserved"
    assert data["env"]["CLAUDE_HANDOFF_SOFT_THRESHOLD"] == "20"
    assert data["permissions"]["allow"] == ["X"]
