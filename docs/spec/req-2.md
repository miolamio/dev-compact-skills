Да, лучше сделать `.dev` **канонической локальной рабочей зоной разработки**, а `.claude/skills` — **репозиторным стандартом**, который учит Claude Code правильно пользоваться этой зоной.

Главный принцип:

```text
.claude/skills/   → коммитим, это правила и workflows
.claude/hooks/    → коммитим, это автоматика
.dev/             → НЕ коммитим, это локальные временные материалы
```

Skills здесь подходят хорошо: в Claude Code skill — это директория с `SKILL.md`; имя директории становится slash-командой, например `.claude/skills/dev-research/SKILL.md` даёт `/dev-research`. Skills можно хранить на уровне проекта в `.claude/skills`, на уровне пользователя в `~/.claude/skills`, или распространять через plugin; поддерживающие файлы вроде шаблонов, примеров и скриптов тоже можно хранить рядом со skill. ([Claude API Docs][1])

---

# 1. Название

Я бы выбрал **`.dev`**.

Причины:

* короче, чем `.development`;
* шире по смыслу: не только development, но и research, artifacts, logs, reviews, external repos;
* удобно писать в промптах и путях;
* хорошо читается как “local development workspace”.

`.development` можно оставить как legacy alias только если уже есть старые проекты, но новый стандарт лучше делать на `.dev`.

---

# 2. Базовая структура `.dev`

```text
.dev/
├── README.md
├── state/
│   ├── context-state.json
│   ├── latest-handoff.json
│   ├── latest-session.json
│   └── index.json
│
├── handoffs/
│   ├── summaries/
│   └── prompts/
│
├── sessions/
│   └── 20260430-153000-feature-auth-flow/
│       ├── summary.md
│       ├── todos.md
│       ├── decisions.md
│       ├── files.md
│       └── commands.log
│
├── research/
│   └── 20260430-oauth-refresh-token-rotation/
│       ├── brief.md
│       ├── notes.md
│       ├── sources.md
│       ├── snippets/
│       ├── artifacts/
│       └── repos/
│
├── external/
│   ├── repos/
│   ├── docs/
│   └── datasets/
│
├── reviews/
│   └── 20260430-pr-142-auth-refactor/
│       ├── review.md
│       ├── findings.md
│       ├── checklist.md
│       ├── evidence/
│       └── patches/
│
├── logs/
│   ├── claude/
│   ├── commands/
│   ├── tests/
│   ├── build/
│   ├── server/
│   ├── hooks/
│   └── code-review/
│
├── artifacts/
│   ├── screenshots/
│   ├── playwright/
│   │   ├── screenshots/
│   │   ├── traces/
│   │   ├── videos/
│   │   ├── test-results/
│   │   └── html-report/
│   ├── coverage/
│   ├── profiles/
│   └── reports/
│
├── scratch/
│   ├── scripts/
│   ├── prototypes/
│   ├── patches/
│   └── tmp/
│
└── archive/
```

---

# 3. Семантика разделов

## `.dev/state`

Машиночитаемое состояние:

```text
.dev/state/context-state.json
.dev/state/latest-handoff.json
.dev/state/latest-session.json
.dev/state/index.json
```

Туда кладём то, что нужно hooks/skills:

* процент заполнения контекста;
* последний handoff;
* последнюю активную сессию;
* индекс созданных research/review/session пакетов.

---

## `.dev/handoffs`

Сюда переносим предыдущую идею с compact/checkpoint:

```text
.dev/handoffs/summaries/
.dev/handoffs/prompts/
```

Формат:

```text
.dev/handoffs/summaries/20260430-153000-manual-checkpoint.md
.dev/handoffs/prompts/20260430-153000-manual-checkpoint.md
.dev/state/latest-handoff.json
```

То есть `.development/summaries` и `.development/prompts` лучше заменить на:

```text
.dev/handoffs/summaries
.dev/handoffs/prompts
```

Так структура становится шире и чище.

---

## `.dev/sessions`

Одна Claude Code сессия или один большой рабочий эпизод:

```text
.dev/sessions/20260430-153000-fix-login-timeout/
├── summary.md
├── todos.md
├── decisions.md
├── files.md
└── commands.log
```

Использование:

* текущие задачи;
* локальные заметки;
* список изменённых/исследованных файлов;
* команды, которые запускались;
* промежуточные решения.

---

## `.dev/research`

Для исследований:

```text
.dev/research/20260430-nextjs-cache-invalidation/
├── brief.md
├── notes.md
├── sources.md
├── snippets/
├── artifacts/
└── repos/
```

Правило: если исследование нужно команде или должно жить долго, его результат потом переносится в `docs/`, `adr/`, `architecture/` или issue. `.dev/research` — это черновик и evidence store, не финальная документация.

---

## `.dev/external`

Для дополнительных репозиториев, документации, датасетов:

```text
.dev/external/repos/
.dev/external/docs/
.dev/external/datasets/
```

Пример:

```text
.dev/external/repos/react-router/
.dev/external/repos/example-saas-template/
.dev/external/docs/stripe-api-cache/
```

Для research-specific внешние репозитории можно класть прямо внутрь конкретного исследования:

```text
.dev/research/20260430-auth-patterns/repos/some-reference-repo/
```

Правило: каждый внешний repo должен иметь запись в `sources.md`:

```md
## Repos

- name: some-reference-repo
  url: git@github.com:org/some-reference-repo.git
  branch: main
  commit: abc123
  purpose: reference implementation for refresh token rotation
```

---

## `.dev/reviews`

Для code review и audit logs:

```text
.dev/reviews/20260430-pr-142-auth-refactor/
├── review.md
├── findings.md
├── checklist.md
├── evidence/
└── patches/
```

Рекомендованный формат `findings.md`:

```md
# Findings

## Critical

## High

## Medium

## Low

## Notes

## Suggested follow-up
```

А `review.md`:

```md
# Code Review

## Scope

## Summary

## Files reviewed

## Main concerns

## Detailed findings

## Evidence

## Recommendation
```

---

## `.dev/logs`

Все noisy логи:

```text
.dev/logs/commands/
.dev/logs/tests/
.dev/logs/build/
.dev/logs/server/
.dev/logs/claude/
.dev/logs/hooks/
.dev/logs/code-review/
```

Пример naming:

```text
.dev/logs/tests/20260430-153000-npm-test.log
.dev/logs/build/20260430-153100-npm-run-build.log
.dev/logs/server/20260430-153200-localhost-3000.log
```

---

## `.dev/artifacts`

Всё визуальное и тяжёлое:

```text
.dev/artifacts/screenshots/
.dev/artifacts/playwright/
.dev/artifacts/coverage/
.dev/artifacts/profiles/
.dev/artifacts/reports/
```

Для Playwright особенно удобно всё завернуть сюда, потому что Playwright поддерживает `outputDir` для test artifacts, HTML reporter можно направить в свой `outputFolder`, а screenshot/video/trace options кладут артефакты в test output directory. ([Playwright][2])

Пример `playwright.config.ts`:

```ts
import { defineConfig } from '@playwright/test';

export default defineConfig({
  outputDir: '.dev/artifacts/playwright/test-results',

  reporter: [
    ['html', {
      outputFolder: '.dev/artifacts/playwright/html-report',
      open: 'never'
    }]
  ],

  use: {
    screenshot: 'only-on-failure',
    video: 'retain-on-failure',
    trace: 'on-first-retry'
  }
});
```

Для ручных screenshot из Playwright:

```ts
await page.screenshot({
  path: '.dev/artifacts/playwright/screenshots/login-page.png',
  fullPage: true
});
```

---

## `.dev/scratch`

Всё временное:

```text
.dev/scratch/scripts/
.dev/scratch/prototypes/
.dev/scratch/patches/
.dev/scratch/tmp/
```

Сюда можно складывать:

* одноразовые Python/Node scripts;
* proof-of-concept код;
* временные patches;
* diff-файлы;
* throwaway utilities.

Правило: код из `.dev/scratch` нельзя импортировать из production/test-кода. Если скрипт стал полезным — переносим в нормальную `scripts/`, `tools/` или `bin/`.

---

# 4. `.gitignore`

В каждом проекте обязательно:

```gitignore
# Local development workspace / AI workspace
.dev/
.development/

# Common fallback artifact dirs if tools were not redirected into .dev
playwright-report/
test-results/
blob-report/
```

Если хочется жёстко защититься от случайного коммита через `git add -f`, можно добавить pre-commit guard.

`.githooks/pre-commit`:

```sh
#!/bin/sh

if git diff --cached --name-only | grep -E '^(\.dev|\.development)/' >/dev/null; then
  echo "Blocked: .dev/ and .development/ must never be committed." >&2
  exit 1
fi
```

В bootstrap:

```bash
git config core.hooksPath .githooks
chmod +x .githooks/pre-commit
```

---

# 5. Набор skills

Я бы сделал не один skill, а маленький набор.

```text
.claude/skills/
├── dev-workspace/
│   └── SKILL.md
├── dev-init/
│   └── SKILL.md
├── dev-checkpoint/
│   └── SKILL.md
├── dev-research/
│   └── SKILL.md
├── dev-review/
│   └── SKILL.md
├── dev-artifact/
│   └── SKILL.md
└── dev-clean/
    └── SKILL.md
```

Почему не один огромный skill: Claude Code загружает полный текст skill только при invocation, а описания skills остаются доступными для выбора. Маленькие skills меньше раздувают контекст и проще переиспользуются. Официально поддерживаются supporting files, а для workflows с side effects можно ставить `disable-model-invocation: true`, чтобы Claude не запускал их сам. ([Claude API Docs][1])

---

## `/dev-workspace`

Фоновый стандарт. Его можно позволить Claude вызывать автоматически.

`.claude/skills/dev-workspace/SKILL.md`:

```md
---
name: dev-workspace
description: Use the local .dev workspace for temporary development materials, research notes, code review logs, Playwright artifacts, screenshots, logs, external reference repos, scratch scripts, and Claude handoffs.
---

# .dev workspace convention

Use `.dev` as the local development workspace.

`.dev` is ignored by Git and must never be used as source-of-truth production code.

Tracked project files belong in normal repository locations.
Temporary, noisy, investigative, or AI-session-specific files belong in `.dev`.

## Directory map

- `.dev/state` — machine-readable state for hooks and skills.
- `.dev/handoffs/summaries` — checkpoint and compact summaries.
- `.dev/handoffs/prompts` — continuation prompts.
- `.dev/sessions` — per-session notes, todos, decisions, command logs.
- `.dev/research` — investigation packages.
- `.dev/external/repos` — cloned reference repositories.
- `.dev/reviews` — code-review logs and findings.
- `.dev/logs` — command, test, build, server, hook, Claude logs.
- `.dev/artifacts` — screenshots, Playwright traces/videos/reports, coverage, profiles.
- `.dev/scratch` — temporary scripts, prototypes, patches, tmp files.
- `.dev/archive` — old local material retained temporarily.

## Rules

1. Always ensure `.dev/` is present in `.gitignore`.
2. Do not commit `.dev` contents.
3. Put temporary screenshots, Playwright output, logs, and throwaway scripts in `.dev`.
4. Put external reference repos under `.dev/external/repos` or under a specific `.dev/research/<topic>/repos`.
5. When research becomes durable team knowledge, promote the result to tracked docs.
6. When scratch code becomes useful, promote it to a tracked `scripts/`, `tools/`, or app-specific location.
7. Do not store secrets in `.dev`.
8. Treat repository state as authoritative; `.dev` is supporting context and evidence.
```

---

## `/dev-init`

Ручная команда для инициализации `.dev`.

`.claude/skills/dev-init/SKILL.md`:

````md
---
name: dev-init
description: Initialize the local .dev workspace, create standard directories, and ensure .dev is ignored by Git.
disable-model-invocation: true
---

Initialize `.dev` for this repository.

Do the following:

1. Create the standard `.dev` directory tree:

- `.dev/state`
- `.dev/handoffs/summaries`
- `.dev/handoffs/prompts`
- `.dev/sessions`
- `.dev/research`
- `.dev/external/repos`
- `.dev/external/docs`
- `.dev/external/datasets`
- `.dev/reviews`
- `.dev/logs/claude`
- `.dev/logs/commands`
- `.dev/logs/tests`
- `.dev/logs/build`
- `.dev/logs/server`
- `.dev/logs/hooks`
- `.dev/logs/code-review`
- `.dev/artifacts/screenshots`
- `.dev/artifacts/playwright/screenshots`
- `.dev/artifacts/playwright/traces`
- `.dev/artifacts/playwright/videos`
- `.dev/artifacts/playwright/test-results`
- `.dev/artifacts/playwright/html-report`
- `.dev/artifacts/coverage`
- `.dev/artifacts/profiles`
- `.dev/artifacts/reports`
- `.dev/scratch/scripts`
- `.dev/scratch/prototypes`
- `.dev/scratch/patches`
- `.dev/scratch/tmp`
- `.dev/archive`

2. Ensure `.gitignore` contains:

```gitignore
.dev/
.development/
playwright-report/
test-results/
blob-report/
````

3. Create `.dev/README.md` explaining that `.dev` is local, ignored, temporary, and not source-of-truth.

4. Create `.dev/state/index.json` if missing.

5. Report only:

* directories created;
* `.gitignore` status;
* next recommended command.

````

---

## `/dev-checkpoint`

Это развитие твоей идеи с 75% контекста.

`.claude/skills/dev-checkpoint/SKILL.md`:

```md
---
name: dev-checkpoint
description: Save a manual Claude Code checkpoint into .dev without compacting or clearing context.
disable-model-invocation: true
argument-hint: [optional checkpoint note]
---

Create a manual checkpoint.

Do not run `/compact`.
Do not clear the session.
Do not continue implementation after writing the checkpoint unless the user asks.

Write:

- `.dev/handoffs/summaries/<UTC timestamp>-manual-checkpoint.md`
- `.dev/handoffs/prompts/<UTC timestamp>-manual-checkpoint.md`
- `.dev/state/latest-handoff.json`

The summary must include:

## Objective
## Acceptance criteria
## Constraints
## Decisions
## Files touched / inspected
## Current state
## Commands / tests
## Open issues
## Next steps

The continuation prompt must be directly pasteable into a fresh Claude Code session.

Additional user notes:

$ARGUMENTS
````

---

## `/dev-research`

Для исследований и внешних репозиториев.

`.claude/skills/dev-research/SKILL.md`:

```md
---
name: dev-research
description: Create or update a structured research package under .dev/research for investigations, external sources, reference repos, notes, and evidence.
argument-hint: [topic]
---

Create or update a research package for:

$ARGUMENTS

Use this location:

`.dev/research/<YYYYMMDD-topic-slug>/`

Create or update:

- `brief.md`
- `notes.md`
- `sources.md`
- `snippets/`
- `artifacts/`
- `repos/`

Research package format:

## brief.md

- Research question
- Context
- Constraints
- Current hypothesis
- Summary
- Recommendation
- Follow-up

## sources.md

For every source, record:

- name
- URL or repo URL
- date accessed
- relevant version / branch / commit if applicable
- why it matters

## notes.md

Use concise notes with links to evidence.

If cloning external repos for analysis, put them in:

`.dev/research/<topic>/repos/`

or, if reused across multiple investigations:

`.dev/external/repos/`

Never treat `.dev/research` as final team documentation. If the result is durable, recommend promoting it to tracked docs.
```

---

## `/dev-review`

Для code review logs.

`.claude/skills/dev-review/SKILL.md`:

```md
---
name: dev-review
description: Create a local code review log under .dev/reviews with findings, evidence, checklist, and optional patch notes.
argument-hint: [branch, PR, commit range, or files]
---

Create a code review package for:

$ARGUMENTS

Use:

`.dev/reviews/<YYYYMMDD-target-slug>/`

Create or update:

- `review.md`
- `findings.md`
- `checklist.md`
- `evidence/`
- `patches/`

`findings.md` structure:

# Findings

## Critical

## High

## Medium

## Low

## Notes

For each finding include:

- severity
- file
- location
- issue
- impact
- recommendation
- evidence

Keep review notes local unless the user asks to convert them into a PR comment, GitHub review, issue, or tracked document.
```

---

## `/dev-artifact`

Для скриншотов, логов, traces.

`.claude/skills/dev-artifact/SKILL.md`:

```md
---
name: dev-artifact
description: Store temporary screenshots, Playwright traces, videos, reports, profiles, coverage, and command logs under .dev/artifacts or .dev/logs.
argument-hint: [artifact purpose]
---

Store temporary development artifacts for:

$ARGUMENTS

Use these locations:

- Screenshots: `.dev/artifacts/screenshots/`
- Playwright screenshots: `.dev/artifacts/playwright/screenshots/`
- Playwright traces: `.dev/artifacts/playwright/traces/`
- Playwright videos: `.dev/artifacts/playwright/videos/`
- Playwright reports: `.dev/artifacts/playwright/html-report/`
- Test results: `.dev/artifacts/playwright/test-results/`
- Coverage: `.dev/artifacts/coverage/`
- Profiles: `.dev/artifacts/profiles/`
- Generic reports: `.dev/artifacts/reports/`
- Command logs: `.dev/logs/commands/`
- Test logs: `.dev/logs/tests/`
- Build logs: `.dev/logs/build/`
- Server logs: `.dev/logs/server/`

Use timestamped filenames:

`<YYYYMMDD-HHMMSS>-<slug>.<ext>`

After storing an artifact, mention the path and why it was created.
```

---

## `/dev-clean`

Безопасная очистка.

`.claude/skills/dev-clean/SKILL.md`:

```md
---
name: dev-clean
description: Propose or perform cleanup of old local .dev materials. Never delete without showing what will be removed.
disable-model-invocation: true
argument-hint: [scope or age, e.g. older-than-7-days]
---

Clean `.dev` according to:

$ARGUMENTS

Rules:

1. First inspect `.dev`.
2. Group candidates by category:
   - old sessions
   - old logs
   - old Playwright artifacts
   - old screenshots
   - old external repos
   - old scratch files
   - archive candidates
3. Show a deletion plan.
4. Do not delete until the user explicitly confirms.
5. Never delete `latest-handoff.json`, latest summary, latest prompt, or active session files unless explicitly requested.
```

---

# 6. Hooks, которые стоит оставить

Для полной автоматизации я бы оставил 3 группы hooks.

Claude Code hooks срабатывают в определённых точках жизненного цикла: `SessionStart` при старте/резюме, `Stop` когда Claude заканчивает ответ, `PreCompact`/`PostCompact` вокруг compaction. Hook получает JSON на stdin; `SessionStart` можно использовать для setup/context, а `Stop` — для предложения пользователю сделать checkpoint/compact после завершения ответа, не посреди работы. ([Claude API Docs][3])

## A. `SessionStart`: создать `.dev` и проверить `.gitignore`

`.claude/settings.json`:

```json
{
  "$schema": "https://json.schemastore.org/claude-code-settings.json",
  "hooks": {
    "SessionStart": [
      {
        "matcher": "startup|resume|clear|compact",
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"$CLAUDE_PROJECT_DIR/.claude/hooks/ensure-dev-workspace.py\"",
            "timeout": 5
          }
        ]
      }
    ]
  }
}
```

`.claude/hooks/ensure-dev-workspace.py`:

```python
#!/usr/bin/env python3

import json
import os
import sys
from pathlib import Path


DEV_DIRS = [
    ".dev/state",
    ".dev/handoffs/summaries",
    ".dev/handoffs/prompts",
    ".dev/sessions",
    ".dev/research",
    ".dev/external/repos",
    ".dev/external/docs",
    ".dev/external/datasets",
    ".dev/reviews",
    ".dev/logs/claude",
    ".dev/logs/commands",
    ".dev/logs/tests",
    ".dev/logs/build",
    ".dev/logs/server",
    ".dev/logs/hooks",
    ".dev/logs/code-review",
    ".dev/artifacts/screenshots",
    ".dev/artifacts/playwright/screenshots",
    ".dev/artifacts/playwright/traces",
    ".dev/artifacts/playwright/videos",
    ".dev/artifacts/playwright/test-results",
    ".dev/artifacts/playwright/html-report",
    ".dev/artifacts/coverage",
    ".dev/artifacts/profiles",
    ".dev/artifacts/reports",
    ".dev/scratch/scripts",
    ".dev/scratch/prototypes",
    ".dev/scratch/patches",
    ".dev/scratch/tmp",
    ".dev/archive",
]


GITIGNORE_LINES = [
    ".dev/",
    ".development/",
    "playwright-report/",
    "test-results/",
    "blob-report/",
]


README = """# .dev

Local development workspace.

This directory is intentionally ignored by Git.

Use it for temporary development materials:

- Claude Code handoffs
- session notes
- research notes
- external reference repos
- code review logs
- command/test/build logs
- Playwright screenshots, traces, videos, reports
- scratch scripts and prototypes

Do not store secrets here.
Do not treat this directory as source-of-truth.
Promote durable knowledge into tracked docs.
"""


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        payload = {}

    root = Path(
        os.environ.get("CLAUDE_PROJECT_DIR")
        or payload.get("cwd")
        or os.getcwd()
    ).resolve()

    for rel in DEV_DIRS:
        (root / rel).mkdir(parents=True, exist_ok=True)

    readme_path = root / ".dev" / "README.md"
    if not readme_path.exists():
        readme_path.write_text(README, encoding="utf-8")

    index_path = root / ".dev" / "state" / "index.json"
    if not index_path.exists():
        index_path.write_text("{}\n", encoding="utf-8")

    gitignore_path = root / ".gitignore"
    existing = ""
    if gitignore_path.exists():
        existing = gitignore_path.read_text(encoding="utf-8", errors="replace")

    missing = [line for line in GITIGNORE_LINES if line not in existing.splitlines()]

    if missing:
        prefix = ""
        if existing and not existing.endswith("\n"):
            prefix = "\n"

        with gitignore_path.open("a", encoding="utf-8") as f:
            f.write(prefix)
            f.write("\n# Local development workspace / AI workspace\n")
            for line in missing:
                f.write(f"{line}\n")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

---

## B. Context threshold hooks

Предыдущую 75% механику просто переводим с `.development` на `.dev`:

```text
.dev/state/context-state.json
.dev/handoffs/summaries/
.dev/handoffs/prompts/
.dev/state/latest-handoff.json
```

Поведение остаётся тем же:

```text
75% контекста → Stop hook предлагает checkpoint/compact → пользователь решает
```

Никакого auto-compact.

---

## C. `PostCompact`: сохранять manual compact summary

После ручного `/compact` писать:

```text
.dev/handoffs/summaries/<timestamp>-manual-compact.md
.dev/handoffs/prompts/<timestamp>-manual-compact.md
.dev/state/latest-handoff.json
```

---

# 7. Что коммитить в проекты

Коммитить:

```text
.claude/settings.json
.claude/hooks/ensure-dev-workspace.py
.claude/hooks/context-statusline.py
.claude/hooks/offer-manual-compact.py
.claude/hooks/save-compact-handoff.py
.claude/hooks/inject-latest-handoff.py
.claude/skills/dev-workspace/SKILL.md
.claude/skills/dev-init/SKILL.md
.claude/skills/dev-checkpoint/SKILL.md
.claude/skills/dev-research/SKILL.md
.claude/skills/dev-review/SKILL.md
.claude/skills/dev-artifact/SKILL.md
.claude/skills/dev-clean/SKILL.md
.gitignore
```

Не коммитить:

```text
.dev/
.development/
```

---

# 8. Как использовать в реальной работе

Типовой сценарий:

```text
/dev-init
```

Создаёт структуру и проверяет `.gitignore`.

```text
/dev-research refresh token rotation approaches
```

Создаёт research package в `.dev/research/...`.

```text
/dev-review current branch against main
```

Создаёт review package в `.dev/reviews/...`.

```text
/dev-checkpoint перед рефакторингом auth middleware
```

Сохраняет summary и continuation prompt без compact.

```text
/compact
```

Только если пользователь сам решил, что пора чистить контекст.

```text
/dev-clean older-than-7-days
```

Сначала показывает план очистки, потом удаляет только после подтверждения.

---

# 9. Правило продвижения материалов из `.dev`

Очень важное правило:

```text
.dev → черновик, evidence, temporary workspace
repo/docs → долговременное знание
src/scripts/tools → долговременный код
issues/PR/comments → коммуникация с командой
```

То есть:

* хорошее исследование из `.dev/research` → в `docs/` или ADR;
* полезный scratch script → в `scripts/` или `tools/`;
* важный review finding → в PR comment или issue;
* временные Playwright screenshots/traces → остаются в `.dev`.

---

# 10. Минимальный bootstrap для нового проекта

```bash
mkdir -p \
  .claude/skills/dev-workspace \
  .claude/skills/dev-init \
  .claude/skills/dev-checkpoint \
  .claude/skills/dev-research \
  .claude/skills/dev-review \
  .claude/skills/dev-artifact \
  .claude/skills/dev-clean \
  .claude/hooks

cat >> .gitignore <<'EOF'

# Local development workspace / AI workspace
.dev/
.development/

# Common fallback artifact dirs
playwright-report/
test-results/
blob-report/
EOF

chmod +x .claude/hooks/*.py 2>/dev/null || true
```

---

Итоговый стандарт я бы сформулировал так:

> `.dev` — локальный, ignored, временный workspace для Claude Code, исследований, логов, артефактов, внешних репозиториев, ревью и handoffs.
> `.claude/skills` — коммитимый набор правил и команд, который заставляет Claude Code consistently использовать `.dev`.
> Всё, что стало долговременным знанием или кодом, должно быть повышено из `.dev` в нормальные tracked-директории проекта.

[1]: https://docs.anthropic.com/en/docs/claude-code/skills "Extend Claude with skills - Claude Code Docs"
[2]: https://playwright.dev/docs/api/class-testconfig "TestConfig | Playwright"
[3]: https://docs.anthropic.com/en/docs/claude-code/hooks "Hooks reference - Claude Code Docs"
