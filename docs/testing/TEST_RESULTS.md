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
| Frontend unit | `npm test` | Vitest 5.1.2, jsdom | **PASS**: 29 tests in 8 files (Phase 2 suites + passport display helpers, verification card, public passport page incl. 404, publish panel blocked/progress/FAILED/UNKNOWN states, Albanian date formatting) |
| Frontend build | `npm run build` | Vite 8.4.2 | **PASS** |
| Frontend manual smoke | Built-in browser: `/` shows real readiness; Shqip toggle; `/p/TP-7Q2M9X4K1D` | Vite dev + uvicorn + compose.dev | **PASS**, no console errors |
| Phase 2 live check | Built-in browser: login, catalogue, wizard create/edit, readiness, conflict, dashboard, viewer read-only, sign-out | Vite dev + uvicorn + compose.dev | **PASS** after 2 fixes (see PHASE_02 report); dates show in English in the embedded browser (no `sq` ICU data there) |
| Backend publication (Phase 3, fakes) | `pytest tests/db/test_publication.py` | real PostgreSQL + in-memory Registry/chain fakes | **PASS**: 17 tests (publish, roles, readiness, one active job, v2 + events, drafts never public, 404s, chain down, KI-02, KI-07, ambiguous + reconcile ×2, tamper, UNAVAILABLE, tenant 404, immutability trigger, interrupted worker, event validation) |
| Backend publication REAL | `pytest -m compellio` | compose.dev: dcap-web v0.0.9 + Anvil + PostgreSQL | **PASS**: 3 passed (2 adapter tests + publish v1 → event → v2 → verify both VERIFIED with Registry copy MATCH → tampered copy MISMATCH) |
| Migration 0002 round trip | `upgrade head` / `downgrade 0001` / `upgrade head`; `alembic check` | trustpass_test | **PASS**, no drift |
| Single-writer guard | start a second worker while one runs | dev | **PASS**: second worker exits 1 ("another publication worker holds the lock") |
| Phase 3 live journey | Built-in browser + real worker: publish v1 and v2 (REPAIRED event), public page at 375 px, auto-verify VERIFIED, v1 VERIFIED, tamper MISMATCH with changed field, Albanian | Vite dev + uvicorn + worker + compose.dev | **PASS** after 1 fix (publish panel refresh) |
| Regression after Phase 4 | `pytest`; `pytest -m compellio`; ruff, format, mypy, `alembic check`; `npm run typecheck`, `npm test`, `npm run build` | dev stack | **PASS**: 89 passed (+1 cookie test), 3 real passed, linters clean, 26 frontend passed, build OK |
| Integrated deployment acceptance | `docker compose up -d --build --wait`; `python infrastructure/scripts/acceptance_demo.py` | compose.yaml (trustpass-demo), through nginx :8080 | **PASS**: 22/22 (sign-in, new draft, real TAR v1, public page, verify + Registry copy MATCH, independent `cast getChecksum`, QR, v2 via PUT, v1 retrievable, tamper MISMATCH). Details: [PHASE_04_DEPLOYMENT.md](../phases/PHASE_04_DEPLOYMENT.md) |
| Restart persistence | `docker compose down` (no -v) + `up -d`; `acceptance_demo.py --recheck TP-DFHZZ9B19W`; full journey again | compose.yaml | **PASS**: 5/5 recheck; 22/22 after restart |
| SPA routes + refresh | direct `/p/{id}` and F5 in the browser at 375 px via `http://192.168.1.7:8080` | compose.yaml | **PASS** |
| QR URL | served SVG byte-identical to segno QR of `http://192.168.1.7:8080/p/TP-DFHZZ9B19W` | compose.yaml | **PASS** |
| Single worker (Docker) | `docker compose run --rm --no-deps worker` | compose.yaml | **PASS**: exit 1, lock held |
| Exposure + bundle secrets | `docker compose ps`; grep in nginx html | compose.yaml | **PASS**: only web:8080 published; no secrets in bundle |
| LAN cookie + Origin | login via `http://192.168.1.7:8080` | compose.yaml | **PASS**: cookie HttpOnly/SameSite=strict/no Secure; foreign Origin 403 |
| Phone QR scan | — | — | NOT_RUN: manual (T-B05); address configured and verified |
| Backup/restore drill | — | — | NOT_RUN (procedure documented) |
| E2E (Playwright, T-B05) | `cd frontend && npm run e2e` | @playwright/test 1.65.2, Google Chrome (channel chrome) + Pixel 7 emulation, **real** integrated stack :8080 (dcap-web + Anvil, nothing mocked) | **PASS**: 18/18, 3 consecutive full runs after the last fix (journey 4: create → composition → save → publish v1 → anonymous verify → event → v2 → history v1 verified → tamper MISMATCH → sq/en; access 5: anonymous 401/redirect, public 200/404, viewer cannot publish, other org 404, not-found page; a11y 3: keyboard-only sign-in + skip link + focus, headings/status/lang/alt, labels; mobile 6: Pixel 7 + reflow 320/375/390/430/768 incl. Albanian). Earlier runs FAILED on 2 test-locator mistakes, 1 real bug (F-05, fixed) and 1 timing flake in the test (fixed) |
| Frontend layout audit (T-B05) | scripted frame audit, 8 pages × 320/375/768/1024 px, Albanian | Vite dev + dev stack | **PASS** after fixes: 0 horizontal overflow, 0 targets < 24 px (before: overflow at 768 px, 7 small targets) |
| Contrast (T-B05) | WCAG relative luminance | tokens | **PASS** after fixes (success text on tint 4.86:1, input borders 3.43:1) |
| Screen reader, OS reduced motion, 200 % zoom, Safari/WebKit | — | — | NOT_RUN (manual) |
| Mobile and QR | — | — | NOT_RUN (T-B03/T-B05) |

| Evidence + revocation (2026-12-10, branch `feature/evidence-and-revocation`) | `pytest`; ruff, format, mypy; `npm run typecheck`, `npm test`, `npm run build` | real PostgreSQL 16 (test DB) + in-memory Registry/chain fakes | **PASS**: 94 passed (+5: upload/type sniffing/limits, roles + tenant 404, anchored evidence + public download + PRIVATE hidden, unpublished evidence not public, revocation v2 with v1 still VERIFIED and re-publish blocked); linters clean; 32 frontend passed (+3); build OK |
| Evidence + revocation UI smoke (2026-12-10) | scripted Chrome: attach PDF → publish → public page at 390 px → "check a file" MATCH and MISMATCH → download 200 → revoke → revoked banner + v2 VERIFIED → home ID lookup (invalid + lowercase valid) | Vite dev + uvicorn + **fake** Registry/chain worker | **PASS** (not the real chain) |
| Sidebar workspace pages (2026-12-10) | `pytest` (+4 in `test_workspace.py`); `npm run typecheck`, `npm test`, `npm run build`; scripted Chrome screenshots of the 5 pages | real PostgreSQL + fakes | **PASS**: 98 backend, 33 frontend; pages render with real API data |
| Evidence + revocation on the REAL stack | `pytest -m compellio`, Playwright E2E, deployment acceptance | compose.dev / compose.yaml | **NOT_RUN** (needs Docker on a developer machine) |

**Mocked vs real:** unit tests use in-memory fakes (`backend/tests/unit/fakes.py`) that model the observed Registry behaviour, including KI-02. Tests marked `compellio` talk only to the real Registry and chain.
