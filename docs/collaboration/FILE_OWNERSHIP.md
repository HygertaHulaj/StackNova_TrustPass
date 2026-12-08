# File Ownership

| Path | Primary owner | Changes by the other developer |
|---|---|---|
| `backend/**`, `infrastructure/**`, `compose*.yaml`, `.env.example` | A | Through a PR reviewed by A |
| `backend/migrations/**` | A only | B requests changes through a task |
| `frontend/**` | B | Through a PR reviewed by B |
| `contracts/openapi/**` | A (generated) | B reviews every change |
| `contracts/schemas/**`, `contracts/examples/**` | Shared | Both review |
| `docs/research`, `docs/business` | Shared | — |
| `README.md`, `AGENTS.md`, `CLAUDE.md`, `docs/TASK_BOARD.md`, `docs/PROJECT_STATUS.md` | Shared | Edit small, focused sections to avoid conflicts |

A `.github/CODEOWNERS` file will be added once the GitHub usernames are confirmed.
