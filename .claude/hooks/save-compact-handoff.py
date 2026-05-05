#!/usr/bin/env python3

import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path


def safe_slug(value: str, max_len: int = 32) -> str:
    cleaned = "".join(ch if ch.isalnum() or ch in ("-", "_") else "-" for ch in value)
    return cleaned[:max_len].strip("-") or "session"


def write_json_atomic(path: Path, data: dict) -> None:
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


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except Exception as exc:
        print(json.dumps({"systemMessage": f"PostCompact parse error: {exc}"}))
        return 0

    root = project_root(payload)
    summaries_dir = root / ".dev" / "handoffs" / "summaries"
    prompts_dir = root / ".dev" / "handoffs" / "prompts"
    state_dir = root / ".dev" / "state"
    for d in (summaries_dir, prompts_dir, state_dir):
        d.mkdir(parents=True, exist_ok=True)

    session_id = safe_slug(payload.get("session_id", "session"))
    trigger = payload.get("trigger", "unknown")
    compact_summary = payload.get("compact_summary", "").strip()
    transcript_path = payload.get("transcript_path", "")

    now = datetime.now(timezone.utc)
    stamp = now.strftime("%Y%m%d-%H%M%S")
    base_name = f"{stamp}-{trigger}-{session_id}"
    summary_path = summaries_dir / f"{base_name}.md"
    prompt_path = prompts_dir / f"{base_name}.md"

    summary_md = f"""# Claude Code compact summary

Generated: {now.isoformat()}
Trigger: {trigger}
Session: {payload.get("session_id", "")}
Transcript: {transcript_path}

## Summary

{compact_summary}

## Notes

This summary was generated after a manual compact.
Repository state is authoritative.
"""

    continuation_prompt = f"""Continue this Claude Code session from the saved handoff.

First read:

@.dev/handoffs/summaries/{summary_path.name}

Then continue the latest unfinished task.

Rules:
1. Treat repository state as authoritative.
2. Do not redo broad discovery unless the summary is insufficient.
3. Before making changes, briefly restate the current objective, constraints, files involved, and next concrete action.
4. Continue implementation from the current repo state.
"""

    summary_path.write_text(summary_md, encoding="utf-8")
    prompt_path.write_text(continuation_prompt, encoding="utf-8")

    (root / ".dev" / "latest-summary.md").write_text(summary_md, encoding="utf-8")
    (root / ".dev" / "latest-prompt.md").write_text(continuation_prompt, encoding="utf-8")

    metadata = {
        "generated_at": now.isoformat(),
        "trigger": trigger,
        "session_id": payload.get("session_id"),
        "summary_path": str(summary_path.relative_to(root)),
        "prompt_path": str(prompt_path.relative_to(root)),
        "transcript_path": transcript_path,
    }
    write_json_atomic(state_dir / "latest-handoff.json", metadata)

    state_path = state_dir / "context-state.json"
    if state_path.exists():
        try:
            cs = json.loads(state_path.read_text(encoding="utf-8"))
        except Exception:
            cs = {}
    else:
        cs = {}
    cs.update({
        "needs_compact_offer": False,
        "last_offered_bucket": 0,
        "last_compact_at": now.isoformat(),
        "last_compact_summary_path": str(summary_path.relative_to(root)),
    })
    write_json_atomic(state_path, cs)

    print(json.dumps({
        "systemMessage": (
            f"Saved compact handoff: "
            f"{summary_path.relative_to(root)} and {prompt_path.relative_to(root)}"
        )
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
