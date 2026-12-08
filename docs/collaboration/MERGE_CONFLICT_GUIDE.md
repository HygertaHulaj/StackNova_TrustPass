# Merge Conflict Guide

- Rebase or merge `develop` into your feature branch **locally** (`git pull --ff-only` on develop, then `git merge develop` on your branch). Do not rebase branches that the other developer has pulled.
- Conflicts in `openapi.json`: do not hand-merge. Regenerate it from the merged backend code.
- Conflicts in generated TS types: regenerate them.
- Conflicts in migrations (two heads): A creates a new merge revision (`alembic merge`). Never edit a merged migration.
- Conflicts in shared docs: keep both entries. Logs and handovers are per-file, so they should not conflict.
- If you are unsure, stop and ask the other developer. Never pick "ours" for their files.
