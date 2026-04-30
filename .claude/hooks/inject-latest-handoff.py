#!/usr/bin/env python3

import json
import os
import sys
from pathlib import Path


MAX_SUMMARY_CHARS = 8000
MAX_PROMPT_CHARS = 4000


def project_root(payload: dict) -> Path:
    return Path(
        os.environ.get("CLAUDE_PROJECT_DIR")
        or payload.get("cwd")
        or os.getcwd()
    ).resolve()


def read_limited(path: Path, limit: int) -> str:
    if not path.exists():
        return ""
    text = path.read_text(encoding="utf-8", errors="replace")
    if len(text) <= limit:
        return text
    return text[:limit] + "\n\n[Truncated by handoff injector]\n"


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        payload = {}

    root = project_root(payload)
    dev = root / ".dev"
    summary_path = dev / "latest-summary.md"
    prompt_path = dev / "latest-prompt.md"

    if not summary_path.exists() and not prompt_path.exists():
        return 0

    summary = read_limited(summary_path, MAX_SUMMARY_CHARS)
    prompt = read_limited(prompt_path, MAX_PROMPT_CHARS)

    print(f"""# Auto-injected development handoff

A previous Claude Code context checkpoint exists in `.dev`.

## Latest summary

{summary}

## Continuation prompt

{prompt}

Use this handoff to continue efficiently. Treat repository state as authoritative.
""")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
