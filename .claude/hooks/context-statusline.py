#!/usr/bin/env python3

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path


THRESHOLD = int(os.environ.get("CLAUDE_HANDOFF_THRESHOLD", "75"))
REMIND_STEP = int(os.environ.get("CLAUDE_HANDOFF_REMIND_STEP", "5"))


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def read_json(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def project_root(payload: dict) -> Path:
    return Path(
        payload.get("workspace", {}).get("project_dir")
        or os.environ.get("CLAUDE_PROJECT_DIR")
        or payload.get("cwd")
        or os.getcwd()
    ).resolve()


def main() -> int:
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw)
    except Exception:
        print("Claude Code")
        return 0

    root = project_root(payload)
    state_path = root / ".dev" / "state" / "context-state.json"
    state = read_json(state_path)

    cw = payload.get("context_window") or {}
    used = cw.get("used_percentage")
    remaining = cw.get("remaining_percentage")

    if used is None:
        print("context: n/a")
        return 0

    try:
        used_float = float(used)
    except Exception:
        print("context: n/a")
        return 0

    bucket = int(used_float // REMIND_STEP) * REMIND_STEP

    state.update({
        "session_id": payload.get("session_id"),
        "transcript_path": payload.get("transcript_path"),
        "project_dir": str(root),
        "threshold": THRESHOLD,
        "remind_step": REMIND_STEP,
        "used_percentage": used_float,
        "remaining_percentage": remaining,
        "current_bucket": bucket,
        "updated_at": utc_now(),
    })

    previous_last_offered = int(state.get("last_offered_bucket") or 0)

    if used_float >= THRESHOLD:
        if bucket > previous_last_offered:
            state["needs_compact_offer"] = True
            state["offer_bucket"] = bucket
        else:
            state["needs_compact_offer"] = False
            state["offer_bucket"] = previous_last_offered
        print(f"⚠ context {used_float:.0f}% — checkpoint suggested")
    else:
        state["needs_compact_offer"] = False
        state["offer_bucket"] = None
        state["last_offered_bucket"] = 0
        print(f"context {used_float:.0f}%")

    write_json(state_path, state)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
