# Test Results

Status values: NOT_RUN, PASS, FAIL, BLOCKED, NOT_APPLICABLE. All results below are real runs on Developer A's machine, 2026-12-08.

| Suite | Command | Environment | Result |
|---|---|---|---|
| Compellio proof | `backend/.venv/Scripts/python infrastructure/compellio/scripts/compellio_proof.py` | upstream compose (dcap-web v0.0.9, anvil) | **PASS**: 0 failures. Details: [COMPELLIO_SMOKE_TEST.md](COMPELLIO_SMOKE_TEST.md) |
| Manual Compellio (CP-13, 15, 16, 18) | see COMPELLIO_SMOKE_TEST.md | upstream compose | **PASS** (hazards KI-02 and KI-07 confirmed) |
| Backend unit + DB (Phase 2) | `cd backend && .venv/Scripts/python -m pytest` | Python 3.12.10; real PostgreSQL 17 `trustpass_test` (compose.dev) | **PASS**: 71 passed (44 unit + 9 auth + 18 product), 2 deselected (real-integration). DB tests skip, never pass, if the DB is unreachable |
| Migration round trip | `alembic upgrade head` / `downgrade base` / `upgrade head`; `alembic check` | trustpass_test | **PASS**, no drift |
| Seed idempotency | `python -m app.scripts.seed` twice | dev DB | **PASS**: 2nd run created 0 rows |
| OpenAPI up to date | `python -m app.scripts.export_openapi --check` | | **PASS** |
| Backend REAL integration | `cd backend && .venv/Scripts/python -m pytest -m compellio` | upstream stack, then again on `compose.dev.yaml` | **PASS**: 2 passed (both runs) |
| Backend lint / format / types | `ruff check app tests`, `ruff format --check`, `mypy app` (strict) | | **PASS** |
| Readiness, live | `GET /api/v1/health/ready` with everything up, then with the chain stopped | compose.dev | **PASS**: 200 `ready`; 503 `degraded` "RPC unreachable" |
| Frontend typecheck | `cd frontend && npm run typecheck` | Node 26.13, TS 6.0.3 | **PASS** |
| Frontend unit | `npm test` | Vitest 5.1.2, jsdom | **PASS**: 19 tests in 7 files (composition, form mapping/validation, composition editor, auth guard + safe redirect, api, i18n, switcher) |
| Frontend build | `npm run build` | Vite 8.4.2 | **PASS** |
| Frontend manual smoke | Built-in browser: `/` shows real readiness; Shqip toggle; `/p/TP-7Q2M9X4K1D` | Vite dev + uvicorn + compose.dev | **PASS**, no console errors |
| Phase 2 live check | Built-in browser: login, catalogue, wizard create/edit, readiness, conflict, dashboard, viewer read-only, sign-out | Vite dev + uvicorn + compose.dev | **PASS** after 2 fixes (see PHASE_02 report); dates show in English in the embedded browser (no `sq` ICU data there) |
| E2E (Playwright) | — | — | NOT_RUN (T-B05) |
| Mobile and QR | — | — | NOT_RUN (T-B03/T-B05) |

**Mocked vs real:** unit tests use in-memory fakes (`backend/tests/unit/fakes.py`) that model the observed Registry behaviour, including KI-02. Tests marked `compellio` talk only to the real Registry and chain.
