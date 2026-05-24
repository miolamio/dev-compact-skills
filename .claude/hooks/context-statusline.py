#!/usr/bin/env python3

import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path


def _env_int(name: str, default: int, *, minimum: int | None = None, maximum: int | None = None) -> int:
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return default
    try:
        value = int(raw)
    except (TypeError, ValueError):
        return default
    if minimum is not None and value < minimum:
        return default
    if maximum is not None and value > maximum:
        return default
    return value


SOFT_THRESHOLD = _env_int("CLAUDE_HANDOFF_SOFT_THRESHOLD", 25, minimum=0, maximum=100)
HARD_THRESHOLD = _env_int("CLAUDE_HANDOFF_HARD_THRESHOLD", 30, minimum=0, maximum=100)
REMIND_STEP = _env_int("CLAUDE_HANDOFF_REMIND_STEP", 5, minimum=1)
if SOFT_THRESHOLD >= HARD_THRESHOLD:
    SOFT_THRESHOLD, HARD_THRESHOLD = 25, 30

C_RESET = "\033[0m"
C_DIM = "\033[2m"
C_CYAN_B = "\033[1;36m"
C_YELLOW_B = "\033[1;33m"
C_MAGENTA_B = "\033[1;35m"
C_BLUE_B = "\033[1;34m"
C_GREEN = "\033[32m"
C_YELLOW = "\033[33m"
C_RED = "\033[31m"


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
        payload.get("workspace", {}).get("project_dir")
        or os.environ.get("CLAUDE_PROJECT_DIR")
        or payload.get("cwd")
        or os.getcwd()
    ).resolve()


def coerce_used(cw: dict) -> float | None:
    raw_used = cw.get("used_percentage")
    if raw_used is not None:
        try:
            return float(raw_used)
        except (TypeError, ValueError):
            pass
    raw_remaining = cw.get("remaining_percentage")
    if raw_remaining is not None:
        try:
            return 100.0 - float(raw_remaining)
        except (TypeError, ValueError):
            pass
    return None


def git_info(cwd: Path) -> tuple[str, str]:
    try:
        branch = subprocess.run(
            ["git", "-c", "core.useBuiltinFSMonitor=false", "branch", "--show-current"],
            cwd=str(cwd), capture_output=True, text=True, timeout=2,
        ).stdout.strip()
        if not branch:
            return ("", "")
        dirty = subprocess.run(
            ["git", "-c", "core.useBuiltinFSMonitor=false", "diff-index", "--quiet", "HEAD", "--"],
            cwd=str(cwd), capture_output=True, timeout=2,
        )
        return (branch, "*" if dirty.returncode != 0 else "")
    except Exception:
        return ("", "")


def progress_bar(used: float) -> str:
    remaining_int = max(0, min(100, round(100 - used)))
    filled = round(remaining_int / 10)
    empty = 10 - filled
    return "[" + "█" * filled + "░" * empty + "]"


def build_status_line(payload: dict, root: Path, used: float | None, level: str | None) -> str:
    parts: list[str] = []

    cwd_str = (payload.get("workspace") or {}).get("current_dir") or payload.get("cwd") or str(root)
    dir_name = Path(cwd_str).name or str(root)
    parts.append(f"{C_CYAN_B}{dir_name}{C_RESET}")

    branch, dirty = git_info(Path(cwd_str))
    if branch:
        parts.append(f"{C_DIM}on{C_RESET} {C_YELLOW_B}{branch}{dirty}{C_RESET}")

    agent_name = (payload.get("agent") or {}).get("name") or ""
    if agent_name:
        parts.append(f"{C_MAGENTA_B}@{agent_name}{C_RESET}")

    if used is None:
        parts.append(f"{C_DIM}context: n/a{C_RESET}")
    else:
        if level == "hard":
            color = C_RED
        elif level == "soft":
            color = C_YELLOW
        else:
            color = C_GREEN
        bar = progress_bar(used)
        remaining_int = max(0, min(100, round(100 - used)))
        bar_seg = f"{color}{bar} {remaining_int}%{C_RESET}"
        if level == "soft":
            bar_seg += f" {C_YELLOW}⚠ checkpoint suggested{C_RESET}"
        elif level == "hard":
            bar_seg += f" {C_RED}⛔ checkpoint required{C_RESET}"
        parts.append(bar_seg)

    cw = payload.get("context_window") or {}
    total_in = int(cw.get("total_input_tokens") or 0)
    total_out = int(cw.get("total_output_tokens") or 0)
    cu = cw.get("current_usage") or {}
    cur_in = int(cu.get("input_tokens") or 0)
    cur_out = int(cu.get("output_tokens") or 0)
    if total_in or total_out:
        segs = []
        if cur_in or cur_out:
            segs.append(f"in:{cur_in} out:{cur_out}")
        segs.append(f"total: in:{total_in} out:{total_out}")
        parts.append(f"{C_DIM}[{' | '.join(segs)}]{C_RESET}")

    output_style = (payload.get("output_style") or {}).get("name") or "default"
    if output_style != "default":
        parts.append(f"{C_DIM}[{output_style}]{C_RESET}")

    vim_mode = (payload.get("vim") or {}).get("mode") or ""
    if vim_mode == "NORMAL":
        parts.append(f"{C_BLUE_B}[N]{C_RESET}")
    elif vim_mode:
        parts.append(f"{C_DIM}[I]{C_RESET}")

    model = (payload.get("model") or {}).get("display_name") or "Claude"
    parts.append(f"{C_DIM}{model}{C_RESET}")

    return " ".join(parts)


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
    used = coerce_used(cw)
    remaining = cw.get("remaining_percentage")

    if used is None:
        print(build_status_line(payload, root, None, None))
        return 0

    bucket = int(used // REMIND_STEP) * REMIND_STEP

    if used >= HARD_THRESHOLD:
        level = "hard"
    elif used >= SOFT_THRESHOLD:
        level = "soft"
    else:
        level = None

    state.update({
        "session_id": payload.get("session_id"),
        "transcript_path": payload.get("transcript_path"),
        "project_dir": str(root),
        "soft_threshold": SOFT_THRESHOLD,
        "hard_threshold": HARD_THRESHOLD,
        "remind_step": REMIND_STEP,
        "used_percentage": used,
        "remaining_percentage": remaining,
        "current_bucket": bucket,
        "updated_at": utc_now(),
    })
    state.pop("threshold", None)

    previous_last_offered = int(state.get("last_offered_bucket") or 0)

    if level is not None:
        if bucket > previous_last_offered:
            state["needs_compact_offer"] = True
            state["offer_level"] = level
            state["offer_bucket"] = bucket
        else:
            state["needs_compact_offer"] = False
            state["offer_level"] = None
            state["offer_bucket"] = previous_last_offered
    else:
        state["needs_compact_offer"] = False
        state["offer_level"] = None
        state["offer_bucket"] = None
        state["last_offered_bucket"] = 0

    write_json(state_path, state)
    print(build_status_line(payload, root, used, level))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
