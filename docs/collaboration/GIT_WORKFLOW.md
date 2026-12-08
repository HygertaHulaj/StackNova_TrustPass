# Git Workflow

## Branches
- `main`: stable and release-ready. It changes only through a PR from `develop` (or `release/*`) after both developers approve.
- `develop`: shared integration branch.
- `feature/*`, `fix/*`, `docs/*`: one task per branch, named after the task (see TASK_BOARD).
- `release/*`: optional, for the Sat 12 Dec freeze.

## Bootstrap (one time, the repo has no commits yet)
1. Commit the Phase 0 docs on `main` (the initial commit), then `git push -u origin main`.
2. `git switch -c develop && git push -u origin develop`.
3. On GitHub, protect `main` and `develop` (require a PR, no force-push) if repository permissions allow it.

## Starting a task
```bash
git status                      # inspect any local changes first; never stash or reset someone else's work
git fetch origin
git switch develop
git pull --ff-only origin develop
git switch -c feature/<task-name>
```

## Commits: Conventional Commits
`feat(compellio): …`, `fix(verification): …`, `docs(api): …`, `test(…)`, `chore(docker): …`, `refactor(…)`.
Commit small and often. Push your feature branch at least twice a day; the deadline is short.

## Integrating
- Open a PR to `develop` using `.github/pull_request_template.md`.
- Changes to the shared contract (OpenAPI, schemas), migrations or auth need a review from the other developer.
- For other changes, during the deadline week the author may self-merge to `develop` once checks pass, and must post a note in the team chat.
- Use squash or merge commits. **Never** force-push `develop` or `main`, and never rewrite shared history.

## Never
Commit `.env`, private keys or volumes. Automatically merge or overwrite the other developer's work. Push to protected branches without authorisation.
