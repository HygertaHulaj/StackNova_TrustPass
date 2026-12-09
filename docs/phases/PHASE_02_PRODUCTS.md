# Phase 2 report: database, authentication, product management

**Date:** 2026-12-08. **Branch:** `feature/phase-2-products` (local, committed, not pushed). **Status:** complete; **gate approved 2026-12-08**.

## Gate criteria

| Criterion | Evidence | Result |
|---|---|---|
| A manufacturer can log in | `tests/db/test_auth.py`; live browser: editor login → redirected back to `/app/products` | PASS |
| Create a valid product | `test_create_get_and_ready` (readiness `ready: true`); live: wizard created "Raft librash prej ahu" | PASS |
| Save a draft and edit it | `test_patch_bumps_revision…`, `test_replace_materials_and_translation`; live: edit → revision 2 | PASS |
| Other organisations cannot access it | `test_other_org_gets_404_everywhere` (GET, readiness, PATCH, PUT, DELETE, list) | PASS |
| Frontend and backend contracts compatible | OpenAPI exported (`export_openapi --check` up to date) → `npm run gen:api` → `vue-tsc` PASS; the live UI works against the real API | PASS |

## What was built
- **Database:** 7 tables, one migration, constraints and indexes ([DATABASE_DESIGN.md](../database/DATABASE_DESIGN.md)); idempotent synthetic seed ([SEED_DATA.md](../database/SEED_DATA.md)).
- **Auth:** Argon2id, HttpOnly SameSite=Strict JWT cookie, login throttle, origin/JSON guard, tenant and role dependencies, audit log ([AUTH_API.md](../api/AUTH_API.md)).
- **Products:** CRUD with archive, composition in basis points, en/sq translations, granularity, furniture attributes, readiness, optimistic locking, dashboard counts ([PRODUCT_API.md](../api/PRODUCT_API.md)).
- **Frontend:** Pinia auth store, route guard (safe redirects only), login, app shell with organisation/role and sign-out, real dashboard, catalogue (search, status filter, pagination, empty/error/loading states), 4-step wizard + review (identity; origin and facility; composition with live total and "fill rest"; care and circularity; server readiness), draft save that sends only changed sections in revision order, conflict handling that keeps user input, read-only mode for viewers and archived products, unsaved-changes guard. All copy in sq and en (key parity checked).

## Live check (built-in browser, 2026-12-08)
Login redirect; catalogue in Albanian; new product with 2 materials (92,5 % + "fill rest" → 100 %); save → revision 1; readiness lists 5 missing items with links to steps; edit → revision 2; simulated concurrent change → conflict message, input kept; dashboard counts real (2 products, 1 ready); English switch; viewer sees read-only; sign-out → clean login. Console: only the expected 401 (initial `/auth/me`) and the deliberate 409.

**Bugs found and fixed during Phase 2:** replacing materials violated the unique position constraint (old rows are now deleted and flushed first); the editor did not reload when navigating between products (id watcher); a request racing sign-out showed "session expired" (handler ignores 401s when already signed out).

## Not done / limitations
- Push and PR into `develop`: not done (waiting for instruction).
- Playwright E2E and mobile test: NOT_RUN (T-B05).
- Embedded browser has no Albanian date data, so dates show in English there; normal Chrome/Firefox include `sq`. Not verified on a real device yet.
- Login throttle is in-memory (single API process); no server-side session revocation.
- Developer B has not reviewed the frontend (built by Developer A + AI).
