import json
import subprocess
import sys
import threading
from pathlib import Path

REPO = Path("/Users/codegeek/src/dev-compact-skills").resolve()
HOOK = REPO / ".claude/hooks/context-statusline.py"


def run_once(project_dir: Path, used: float):
    payload = {
        "workspace": {"project_dir": str(project_dir)},
        "context_window": {"used_percentage": used, "remaining_percentage": 100 - used},
    }
    subprocess.run(
        [sys.executable, str(HOOK)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        env={"CLAUDE_PROJECT_DIR": str(project_dir), "PATH": "/usr/bin:/bin", "HOME": str(project_dir)},
        cwd=str(project_dir),
        timeout=10,
    )


def test_concurrent_writes_no_race(tmp_path):
    (tmp_path / ".dev" / "state").mkdir(parents=True)
    threads = [threading.Thread(target=run_once, args=(tmp_path, 20 + i)) for i in range(20)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    state_path = tmp_path / ".dev" / "state" / "context-state.json"
    assert state_path.exists(), "state file must exist after concurrent writes"
    data = json.loads(state_path.read_text())
    assert "used_percentage" in data
    leftover = list((tmp_path / ".dev" / "state").glob("*.tmp*"))
    assert leftover == [], f"no orphan .tmp files allowed: {leftover}"
