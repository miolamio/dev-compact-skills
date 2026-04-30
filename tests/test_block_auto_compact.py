import json
from pathlib import Path


HOOK = ".claude/hooks/block-auto-compact.py"


def test_always_blocks(tmp_project: Path, run_hook):
    result = run_hook(HOOK, {"trigger": "auto"}, tmp_project)
    assert result.returncode == 0
    out = json.loads(result.stdout)
    assert out["decision"] == "block"
    assert "auto-compact" in out["reason"].lower()
