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
```

3. Create `.dev/README.md` explaining that `.dev` is local, ignored, temporary, and not source-of-truth.

4. Create `.dev/state/index.json` if missing.

5. Report only:

- directories created;
- `.gitignore` status;
- next recommended command.
