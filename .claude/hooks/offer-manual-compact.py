#!/usr/bin/env python3

import json
import os
import sys
import tempfile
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
    fd, tmp_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except FileNotFoundError:
            pass
        raise


def project_root(payload: dict) -> Path:
    return Path(
        os.environ.get("CLAUDE_PROJECT_DIR")
        or payload.get("cwd")
        or os.getcwd()
    ).resolve()


SOFT_BODY = """\
Context is about {used:.0f}% used (~{remaining:.0f}% remaining).
Consider checkpointing now so you can resume later with a fresh context.

Options:
1. `/dev-checkpoint` — save a summary and continuation prompt under `.dev`, no compact.
2. `/compact` — run a manual compact now; the post-compact hook will save the compact summary.
3. `continue without compact` — keep working as is."""


HARD_BODY = """\
Context is about {used:.0f}% used — hard threshold reached.
Strongly recommend a checkpoint or compact before continuing further.

Recommended options:
1. `/dev-checkpoint` — save a summary and continuation prompt under `.dev` (preserves work; does not free context).
2. `/compact` — run a manual compact now; the post-compact hook will save the compact summary and free context.

Do not offer "continue without compact"."""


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
    soft = int(state.get("soft_threshold") or 25)
    hard = int(state.get("hard_threshold") or 30)

    level = state.get("offer_level")
    if level not in ("soft", "hard"):
        if used >= hard:
            level = "hard"
        elif used >= soft:
            level = "soft"
        else:
            return 0

    if level == "hard" and used < hard:
        level = "soft"
    if level == "soft" and used < soft:
        return 0

    bucket = int(state.get("offer_bucket") or state.get("current_bucket") or 0)

    state["needs_compact_offer"] = False
    state["offer_level"] = None
    state["last_offered_bucket"] = bucket
    state["last_offer_at"] = utc_now()
    write_json(state_path, state)

    raw_remaining = state.get("remaining_percentage")
    try:
        remaining = float(raw_remaining) if raw_remaining is not None else 100.0 - used
    except (TypeError, ValueError):
        remaining = 100.0 - used
    if remaining < 0:
        remaining = 0.0

    body = (
        HARD_BODY.format(used=used)
        if level == "hard"
        else SOFT_BODY.format(used=used, remaining=remaining)
    )

    reason = (
        f"Context window usage is approximately {used:.0f}%, which crossed the project checkpoint threshold.\n\n"
        "Do not run /compact automatically.\n"
        "Do not create files automatically unless the user approves.\n\n"
        "Ask the user, briefly, with these options:\n\n"
        f"{body}\n\n"
        "Wait for the user's decision."
    )

    print(json.dumps({"decision": "block", "reason": reason}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
