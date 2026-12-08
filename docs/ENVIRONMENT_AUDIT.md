# Environment Audit (Phase 0)

**Date:** 2026-12-08. **Machine:** Developer A's workstation (Windows 11 Home 10.0.26300). **Method:** non-destructive version and status commands only.

| Item | Result | Status |
|---|---|---|
| Working directory | `C:\Users\Gaming\Desktop\StackNova_TrustPass` | — |
| Git repository | Initialised. Branch `main`, **no commits**, clean tree. Remote `origin` = `https://github.com/HygertaHulaj/StackNova_TrustPass.git` | OK |
| Existing code | None (empty repository) | — |
| Git | 2.56.0.windows.4 | OK |
| Docker CLI | 29.9.3 | OK |
| Docker Compose | v5.7.1 | OK |
| **Docker daemon** | `failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine` | **BLOCKER for Phase 1.** Start Docker Desktop. |
| Python | 3.12.10 (`python`); 3.15.2 (`py` launcher default) | OK. Use **3.12** for the backend: every selected library supports it. |
| uv | not installed | Optional. Use `pip` and `venv`, or install uv. |
| Node.js / npm | v26.13.0 / 11.20.0 | OK |
| GitHub CLI (`gh`) | not installed | Optional (PRs, branch protection). |
| Disk (C:) | 254 GB free of 464 GB | OK |
| Ports 80, 443, 5100, 5173, 5432, 6060, 8000, 8080, 8545 | No listening process found (`netstat -ano`) while Docker was stopped | OK (check again after Docker starts) |
| Internet | github.com, ghcr.io, pypi.org and registry.npmjs.org reachable. kutia.net blocks clients without a browser user agent (Cloudflare 403). | OK |

## Actions before Phase 1

1. **Start Docker Desktop.** Then run `docker info` and confirm the WSL2 backend.
2. Developer B repeats this audit on their machine and records the results in `docs/handovers/developer-b/`.
3. Optional: install `gh` (`winget install GitHub.cli`) for PR workflows.
