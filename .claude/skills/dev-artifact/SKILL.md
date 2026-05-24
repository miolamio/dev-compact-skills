---
name: dev-artifact
description: Use when the user produces or wants to file away an ephemeral artifact — screenshots, Playwright traces/videos, reports, profiles, coverage, or command logs. Routes the file under `.dev/artifacts/` or `.dev/logs/` instead of polluting the source tree.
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

Use timestamped filenames in UTC:

`<YYYYMMDD-HHMMSS>-<slug>.<ext>`

After storing an artifact, mention the path and why it was created.
