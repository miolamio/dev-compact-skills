import json
import os
import subprocess
import sys
from pathlib import Path

import pytest


REPO_ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def tmp_project(tmp_path: Path) -> Path:
    """A fresh fake project directory with no .dev/, no .gitignore."""
    return tmp_path


@pytest.fixture
def run_hook():
    """
    Invoke a hook script as a subprocess with stdin JSON and
    CLAUDE_PROJECT_DIR pointing at the project dir under test.

    Returns CompletedProcess. Caller asserts on returncode/stdout/stderr
    and inspects the project_dir for side effects.
    """

    def _run(hook_relpath: str, payload: dict, project_dir: Path,
             extra_env: dict | None = None) -> subprocess.CompletedProcess:
        hook_path = REPO_ROOT / hook_relpath
        env = {
            "CLAUDE_PROJECT_DIR": str(project_dir),
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME": os.environ.get("HOME", str(project_dir)),
        }
        if extra_env:
            env.update(extra_env)
        return subprocess.run(
            [sys.executable, str(hook_path)],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            env=env,
            cwd=str(project_dir),
            timeout=10,
        )

    return _run
