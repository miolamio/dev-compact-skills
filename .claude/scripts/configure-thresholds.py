#!/usr/bin/env python3
"""Configure CLAUDE_HANDOFF_* thresholds in user or project settings.json."""

import argparse
import json
import os
import tempfile
from pathlib import Path


KEYS = {
    "soft": "CLAUDE_HANDOFF_SOFT_THRESHOLD",
    "hard": "CLAUDE_HANDOFF_HARD_THRESHOLD",
    "step": "CLAUDE_HANDOFF_REMIND_STEP",
}
DEFAULTS = {"soft": 25, "hard": 30, "step": 5}


def settings_path(scope: str) -> Path:
    if scope == "global":
        return Path.home() / ".claude" / "settings.json"
    return Path.cwd() / ".claude" / "settings.json"


def load(path: Path) -> dict:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def save(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write("\n")
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except FileNotFoundError:
            pass
        raise


def show(scope: str) -> int:
    path = settings_path(scope)
    data = load(path)
    env = data.get("env", {})
    print(f"Scope: {scope} ({path})")
    for key, env_name in KEYS.items():
        value = env.get(env_name)
        if value is None:
            print(f"  {env_name} = <unset> (default {DEFAULTS[key]})")
        else:
            print(f"  {env_name} = {value}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  configure-thresholds.py --show\n"
            "  configure-thresholds.py --soft 20 --hard 28\n"
            "  configure-thresholds.py --scope project --soft 30 --hard 40\n"
            "  configure-thresholds.py --reset\n"
        ),
    )
    parser.add_argument("--scope", choices=("global", "project"), default="global",
                        help="settings file to update (default: global)")
    parser.add_argument("--soft", type=int, help="soft threshold, 0-100")
    parser.add_argument("--hard", type=int, help="hard threshold, 0-100")
    parser.add_argument("--step", type=int, help="remind step, >=1")
    parser.add_argument("--show", action="store_true", help="print current values and exit")
    parser.add_argument("--reset", action="store_true",
                        help="remove all CLAUDE_HANDOFF_* env vars from this scope")
    args = parser.parse_args()

    if args.show:
        return show(args.scope)

    path = settings_path(args.scope)
    data = load(path)
    env = data.setdefault("env", {})

    if args.reset:
        removed = [name for name in KEYS.values() if env.pop(name, None) is not None]
        save(path, data)
        print(f"Reset {path}:")
        if removed:
            for name in removed:
                print(f"  removed {name}")
        else:
            print("  (no CLAUDE_HANDOFF_* keys to remove)")
        return 0

    new = {key: getattr(args, key) for key in ("soft", "hard", "step") if getattr(args, key) is not None}
    if not new:
        parser.error("provide --soft, --hard, --step, --show, or --reset")

    soft = new.get("soft", int(env.get(KEYS["soft"], DEFAULTS["soft"])))
    hard = new.get("hard", int(env.get(KEYS["hard"], DEFAULTS["hard"])))
    step = new.get("step", int(env.get(KEYS["step"], DEFAULTS["step"])))

    if not (0 <= soft <= 100):
        parser.error(f"--soft out of range (must be 0-100): {soft}")
    if not (0 <= hard <= 100):
        parser.error(f"--hard out of range (must be 0-100): {hard}")
    if soft >= hard:
        parser.error(f"--soft ({soft}) must be < --hard ({hard})")
    if step < 1:
        parser.error(f"--step must be >= 1: {step}")

    for key, val in new.items():
        env[KEYS[key]] = str(val)

    save(path, data)
    print(f"Updated {path}:")
    for env_name in KEYS.values():
        if env_name in env:
            print(f"  {env_name} = {env[env_name]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
