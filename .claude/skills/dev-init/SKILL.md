---
name: dev-init
description: Manually initialize the local .dev workspace, create standard directories, and ensure .dev is ignored by Git. Use only when the SessionStart hook is unavailable or the workspace needs an explicit re-bootstrap.
disable-model-invocation: true
---

Initialize `.dev` for this repository.

The `SessionStart` hook `ensure-dev-workspace.py` performs the same work
automatically on every session start. This skill is the manual, idempotent
equivalent — use it when you need to re-create the workspace explicitly,
or when running outside a hook-enabled context.

Do the following:

1. Run the idempotent bootstrap directly from the repo root:

   ```bash
   echo '{}' | python3 "${CLAUDE_PROJECT_DIR:-$PWD}/.claude/hooks/ensure-dev-workspace.py"
   ```

   That hook is the single source of truth for the `.dev` directory tree,
   the `.gitignore` lines, `.dev/README.md`, and `.dev/state/index.json` —
   see its `DEV_DIRS` and `GITIGNORE_LINES` constants. Do not duplicate
   the directory list here.

2. After the hook runs, verify by listing `.dev/` and checking that
   `.gitignore` contains `.dev/`, `.development/`, `playwright-report/`,
   `test-results/`, `blob-report/`.

3. Report only:

   - which directories were created (if any);
   - whether `.gitignore` was patched;
   - the next recommended command.
