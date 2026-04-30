#!/usr/bin/env python3

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path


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
        os.environ.get("CLAUDE_PROJECT_DIR")
        or payload.get("cwd")
        or os.getcwd()
    ).resolve()


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return 0

    if payload.get("stop_hook_active"):
        return 0

    root = project_root(payload)
    state_path = root / ".dev" / "state" / "context-state.json"
    state = read_json(state_path)

    if not state.get("needs_compact_offer"):
        return 0

    used = float(state.get("used_percentage") or 0)
    threshold = int(state.get("threshold") or 75)
    if used < threshold:
        return 0

    bucket = int(state.get("offer_bucket") or state.get("current_bucket") or 0)

    state["needs_compact_offer"] = False
    state["last_offered_bucket"] = bucket
    state["last_offer_at"] = utc_now()
    write_json(state_path, state)

    reason = f"""
Context window usage is approximately {used:.0f}%, which crossed the project checkpoint threshold.

Do not run /compact automatically.
Do not create files automatically unless the user approves.

Ask the user in Russian, briefly, with these options:

Контекст уже примерно {used:.0f}%. Лучше сделать checkpoint перед продолжением.

Варианты:
1. `/checkpoint` — сохранить summary и continuation prompt в `.dev`, без compact.
2. `/compact` — вручную compact сейчас; после него hook сохранит compact summary.
3. `продолжай без compact` — продолжить работу как есть.

Wait for the user's decision.
""".strip()

    print(json.dumps({"decision": "block", "reason": reason}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
