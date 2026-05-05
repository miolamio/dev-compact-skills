Да, тогда **не надо делать auto-compact на 75%**. Надо делать **auto-offer на 75%**, а сам compact оставлять только за пользователем.

Главное изменение: вместо `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE=75` ставим `DISABLE_AUTO_COMPACT=1`. Это отключает автоматический compact, но оставляет ручной `/compact` доступным. Процент заполнения берём из `statusLine.context_window.used_percentage`, потому что status line получает эти данные напрямую и обновляется после сообщений ассистента. А предложение пользователю делаем через `Stop` hook, потому что он срабатывает только когда Claude уже закончил ответ, то есть не посреди tool-loop или редактирования файлов. ([Claude][1])

Архитектура такая:

```text
Claude работает
  ↓
statusLine видит context_window.used_percentage >= 75
  ↓
пишет флаг в .development/context-state.json
  ↓
Stop hook после завершения ответа предлагает пользователю checkpoint/compact
  ↓
пользователь выбирает:
  - /checkpoint → сохранить handoff без очистки контекста
  - /compact → вручную compact
  - продолжай → ничего не делать
  ↓
PostCompact после ручного /compact сохраняет compact_summary в .development
  ↓
SessionStart после compact/clear/resume inject'ит latest handoff обратно
```

---

## 1. `.claude/settings.json`

```json
{
  "$schema": "https://json.schemastore.org/claude-code-settings.json",
  "env": {
    "DISABLE_AUTO_COMPACT": "1"
  },
  "statusLine": {
    "type": "command",
    "command": "python3 -c 'import json,sys,subprocess,os; data=sys.stdin.read(); project=json.loads(data).get(\"workspace\",{}).get(\"project_dir\") or os.getcwd(); subprocess.run([\"python3\", os.path.join(project,\".claude/hooks/context-statusline.py\")], input=data, text=True)'"
  },
  "hooks": {
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"$CLAUDE_PROJECT_DIR/.claude/hooks/offer-manual-compact.py\"",
            "timeout": 5
          }
        ]
      }
    ],
    "PreCompact": [
      {
        "matcher": "auto",
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"$CLAUDE_PROJECT_DIR/.claude/hooks/block-auto-compact.py\"",
            "timeout": 5
          }
        ]
      }
    ],
    "PostCompact": [
      {
        "matcher": "manual",
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"$CLAUDE_PROJECT_DIR/.claude/hooks/save-compact-handoff.py\"",
            "timeout": 10
          }
        ]
      }
    ],
    "SessionStart": [
      {
        "matcher": "compact|clear|resume",
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"$CLAUDE_PROJECT_DIR/.claude/hooks/inject-latest-handoff.py\"",
            "timeout": 5
          }
        ]
      }
    ]
  }
}
```

`PreCompact` умеет блокировать compact, а `PostCompact` получает `compact_summary` после compact. `SessionStart` с matcher `compact` срабатывает после compaction, а также может срабатывать после `/clear` и `/resume`, что удобно для восстановления handoff. ([Claude API Docs][2])

---

## 2. `.claude/hooks/context-statusline.py`

Этот скрипт — датчик. Он не просит compact. Он только показывает процент и пишет состояние в `.development/context-state.json`.

```python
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
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def main() -> int:
    raw = sys.stdin.read()

    try:
        payload = json.loads(raw)
    except Exception:
        print("Claude Code")
        return 0

    project_dir = Path(
        payload.get("workspace", {}).get("project_dir")
        or payload.get("cwd")
        or os.getcwd()
    ).resolve()

    dev_dir = project_dir / ".development"
    summaries_dir = dev_dir / "summaries"
    prompts_dir = dev_dir / "prompts"

    summaries_dir.mkdir(parents=True, exist_ok=True)
    prompts_dir.mkdir(parents=True, exist_ok=True)

    state_path = dev_dir / "context-state.json"
    state = read_json(state_path)

    context_window = payload.get("context_window") or {}
    used = context_window.get("used_percentage")
    remaining = context_window.get("remaining_percentage")

    if used is None:
        print("context: n/a")
        return 0

    try:
        used_float = float(used)
    except Exception:
        print("context: n/a")
        return 0

    bucket = int(used_float // REMIND_STEP) * REMIND_STEP

    previous_last_offered_bucket = int(state.get("last_offered_bucket") or 0)

    state.update({
        "session_id": payload.get("session_id"),
        "transcript_path": payload.get("transcript_path"),
        "project_dir": str(project_dir),
        "threshold": THRESHOLD,
        "remind_step": REMIND_STEP,
        "used_percentage": used_float,
        "remaining_percentage": remaining,
        "current_bucket": bucket,
        "updated_at": utc_now()
    })

    if used_float >= THRESHOLD:
        if previous_last_offered_bucket < bucket:
            state["needs_compact_offer"] = True
            state["offer_bucket"] = bucket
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
```

---

## 3. `.claude/hooks/offer-manual-compact.py`

Этот hook срабатывает **после завершения ответа Claude**. Он не делает compact. Он один раз заставляет Claude коротко спросить пользователя, что делать дальше.

```python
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
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return 0

    # Prevent infinite Stop hook loop.
    if payload.get("stop_hook_active"):
        return 0

    project_dir = Path(
        os.environ.get("CLAUDE_PROJECT_DIR")
        or payload.get("cwd")
        or os.getcwd()
    ).resolve()

    state_path = project_dir / ".development" / "context-state.json"
    state = read_json(state_path)

    if not state.get("needs_compact_offer"):
        return 0

    used = float(state.get("used_percentage") or 0)
    threshold = int(state.get("threshold") or 75)
    bucket = int(state.get("offer_bucket") or state.get("current_bucket") or 0)

    if used < threshold:
        return 0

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
1. `/checkpoint` — сохранить summary и continuation prompt в `.development`, без compact.
2. `/compact` — вручную compact сейчас; после него hook сохранит compact summary.
3. `продолжай без compact` — продолжить работу как есть.

Wait for the user's decision.
"""

    print(json.dumps({
        "decision": "block",
        "reason": reason.strip()
    }, ensure_ascii=False))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

---

## 4. `.claude/hooks/block-auto-compact.py`

Это страховка. Если auto-compact всё-таки попытается сработать, он будет заблокирован. Ручной `/compact` не блокируется.

```python
#!/usr/bin/env python3

import json

print(json.dumps({
    "decision": "block",
    "reason": (
        "Auto-compact is disabled by project policy. "
        "Ask the user whether to run /checkpoint or manual /compact instead."
    )
}))
```

---

## 5. `.claude/hooks/save-compact-handoff.py`

Этот hook работает **после ручного `/compact`** и сохраняет официальный `compact_summary`.

```python
#!/usr/bin/env python3

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path


def safe_slug(value: str, max_len: int = 32) -> str:
    cleaned = "".join(ch if ch.isalnum() or ch in ("-", "_") else "-" for ch in value)
    return cleaned[:max_len].strip("-") or "session"


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except Exception as exc:
        print(json.dumps({
            "systemMessage": f"Failed to parse PostCompact hook input: {exc}"
        }))
        return 0

    project_dir = Path(
        os.environ.get("CLAUDE_PROJECT_DIR")
        or payload.get("cwd")
        or os.getcwd()
    ).resolve()

    dev_dir = project_dir / ".development"
    summaries_dir = dev_dir / "summaries"
    prompts_dir = dev_dir / "prompts"

    summaries_dir.mkdir(parents=True, exist_ok=True)
    prompts_dir.mkdir(parents=True, exist_ok=True)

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

@.development/summaries/{summary_path.name}

Then continue the latest unfinished task.

Rules:
1. Treat repository state as authoritative.
2. Do not redo broad discovery unless the summary is insufficient.
3. Before making changes, briefly restate the current objective, constraints, files involved, and next concrete action.
4. Continue implementation from the current repo state.
"""

    summary_path.write_text(summary_md, encoding="utf-8")
    prompt_path.write_text(continuation_prompt, encoding="utf-8")

    (dev_dir / "latest-summary.md").write_text(summary_md, encoding="utf-8")
    (dev_dir / "latest-prompt.md").write_text(continuation_prompt, encoding="utf-8")

    metadata = {
        "generated_at": now.isoformat(),
        "trigger": trigger,
        "session_id": payload.get("session_id"),
        "summary_path": str(summary_path.relative_to(project_dir)),
        "prompt_path": str(prompt_path.relative_to(project_dir)),
        "transcript_path": transcript_path
    }

    (dev_dir / "latest-handoff.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    # Reset context warning state after compact.
    state_path = dev_dir / "context-state.json"
    if state_path.exists():
        try:
            state = json.loads(state_path.read_text(encoding="utf-8"))
        except Exception:
            state = {}
    else:
        state = {}

    state.update({
        "needs_compact_offer": False,
        "last_offered_bucket": 0,
        "last_compact_at": now.isoformat(),
        "last_compact_summary_path": str(summary_path.relative_to(project_dir))
    })

    state_path.write_text(
        json.dumps(state, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print(json.dumps({
        "systemMessage": (
            f"Saved manual compact handoff: "
            f"{summary_path.relative_to(project_dir)} and "
            f"{prompt_path.relative_to(project_dir)}"
        )
    }, ensure_ascii=False))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

---

## 6. `.claude/hooks/inject-latest-handoff.py`

После `/compact`, `/clear` или `/resume` этот hook добавит последний handoff обратно в контекст.

```python
#!/usr/bin/env python3

import os
import sys
import json
from pathlib import Path


MAX_SUMMARY_CHARS = 8000
MAX_PROMPT_CHARS = 4000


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

    project_dir = Path(
        os.environ.get("CLAUDE_PROJECT_DIR")
        or payload.get("cwd")
        or os.getcwd()
    ).resolve()

    dev_dir = project_dir / ".development"
    summary_path = dev_dir / "latest-summary.md"
    prompt_path = dev_dir / "latest-prompt.md"

    if not summary_path.exists() and not prompt_path.exists():
        return 0

    summary = read_limited(summary_path, MAX_SUMMARY_CHARS)
    prompt = read_limited(prompt_path, MAX_PROMPT_CHARS)

    print(f"""# Auto-injected development handoff

A previous Claude Code context checkpoint exists in `.development`.

## Latest summary

{summary}

## Continuation prompt

{prompt}

Use this handoff to continue efficiently. Treat repository state as authoritative.
""")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

---

## 7. `.claude/commands/checkpoint.md`

Это ручная команда, которую пользователь запускает, когда согласен сохранить handoff, но ещё не хочет compact.

Файлы в `.claude/commands/*.md` всё ещё создают slash-команды, хотя Claude Code сейчас рекомендует skills как более новый механизм. Для такого простого checkpoint-команда подходит нормально. ([Claude API Docs][3])

```md
---
description: Save a manual session handoff before compacting
argument-hint: [optional notes]
---

Create a manual Claude Code session checkpoint.

Do not run `/compact`.
Do not clear the conversation.
Do not continue implementation after writing the files unless the user asks.

Create these directories if missing:

- `.development/summaries`
- `.development/prompts`

Write a new summary file:

`.development/summaries/<UTC timestamp>-manual-checkpoint.md`

Write a new continuation prompt file:

`.development/prompts/<UTC timestamp>-manual-checkpoint.md`

Also update:

- `.development/latest-summary.md`
- `.development/latest-prompt.md`
- `.development/latest-handoff.json`

The summary must include:

## Objective
Current user objective and acceptance criteria.

## Constraints
Explicit constraints, preferences, and things not to do.

## Decisions
Important decisions already made.

## Files touched / inspected
Files changed, files read, and important code locations.

## Current state
What has been implemented or discovered so far.

## Commands / tests
Commands run and their results.

## Open issues
Blockers, risks, unresolved questions.

## Next steps
Concrete next actions.

The continuation prompt must be directly pasteable into a fresh Claude Code session.

After writing the files, respond with:

1. Paths written.
2. One-line summary of the current state.
3. Recommendation: run `/compact` manually if the user wants to clean context now.

Additional user notes:

$ARGUMENTS
```

---

## 8. Bootstrap

```bash
mkdir -p .claude/hooks .claude/commands .development/summaries .development/prompts

chmod +x .claude/hooks/context-statusline.py
chmod +x .claude/hooks/offer-manual-compact.py
chmod +x .claude/hooks/block-auto-compact.py
chmod +x .claude/hooks/save-compact-handoff.py
chmod +x .claude/hooks/inject-latest-handoff.py
```

---

## Поведение в работе

Когда контекст доходит до 75%, Claude **не делает compact**. После завершения текущего ответа он говорит примерно:

```text
Контекст уже примерно 76%. Лучше сделать checkpoint перед продолжением.

Варианты:
1. /checkpoint — сохранить summary и continuation prompt в .development, без compact.
2. /compact — вручную compact сейчас; после него hook сохранит compact summary.
3. продолжай без compact — продолжить работу как есть.
```

То есть compact больше не происходит в середине задачи. Пользователь сам выбирает момент. Автоматизировано только обнаружение риска, предложение checkpoint и сохранение handoff после ручного compact.

[1]: https://code.claude.com/docs/en/env-vars "Environment variables - Claude Code Docs"
[2]: https://docs.anthropic.com/en/docs/claude-code/hooks "Hooks reference - Claude Code Docs"
[3]: https://docs.anthropic.com/en/docs/claude-code/skills "Extend Claude with skills - Claude Code Docs"
