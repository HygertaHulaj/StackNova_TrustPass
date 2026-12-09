# PR: Phase 2–3: products, publication, public passport and verification

**Base:** `develop` · **Head:** `feature/phase-3-publication` · **Commits:** `301cde3` (Phase 2), `51f81b3` (Phase 3)

## Summary
Manufacturers sign in, create product drafts (identity, origin, composition, circularity, sq/en text), add lifecycle events and publish Digital Product Passports through the **real Compellio Registry API** (dcap-web v0.0.9 on Anvil 31337). Buyers open `/p/{publicId}` (from a QR code) without logging in and verify each version against the on-chain checksum.

## Phase 2 (301cde3)
- **DB** migration `0001`: organizations, users, memberships, products, product_materials, product_translations, audit_logs; seed of synthetic demo data.
- **Auth:** Argon2id, HttpOnly SameSite=Strict JWT cookie, login throttle, Origin guard, roles, cross-organisation access → 404.
- **Product API:** CRUD/archive, materials (basis points), translations, readiness, optimistic locking (`expectedRevision`), dashboard summary.
- **Frontend:** login, dashboard, catalogue, 4-step product wizard (sq/en).

## Phase 3 (51f81b3)
- **DB** migration `0002`: lifecycle_events, passports, publication_jobs, passport_versions (insert-only trigger, ADR-005; one active job per passport).
- **Publication:** payload schema v1 → RFC 8785 JCS → SHA-256; `POST /products/{id}/publish` → 202 + queued job; single worker (advisory lock, `SKIP LOCKED`) writes POST/PUT TAR and **verifies on-chain** (`totalVersions`, `getChecksum`) before SUCCEEDED; ambiguous writes → UNKNOWN (no auto-retry) + manual reconcile via `/TAR/find` (ADR-006).
- **Public API:** passport by version, verify (VERIFIED/MISMATCH/UNAVAILABLE/NOT_REGISTERED/INVALID_PROOF + Registry copy check), tamper demo (`verify-payload`), QR SVG/PNG.
- **Frontend:** publish panel (status polling, blocked reasons, UNKNOWN handling, version history, QR), lifecycle events, public passport page with verification card, version switcher and tamper demo.
- Docs: [PUBLICATION_API.md](../api/PUBLICATION_API.md), [DATABASE_DESIGN.md](../database/DATABASE_DESIGN.md), [PHASE_02](../phases/PHASE_02_PRODUCTS.md), [PHASE_03](../phases/PHASE_03_PUBLICATION.md).

## API changes
New: `/auth/*`, `/products*`, `/dashboard/summary`, `/products/{id}/publish`, `/products/{id}/publication`, `/publication-jobs/{id}`, `/publication-jobs/{id}/reconcile`, `/products/{id}/lifecycle-events`, `/public/passports/{publicId}` (+ `/verify`, `/verify-payload`, `/qr.svg`, `/qr.png`). Contract: `contracts/openapi/openapi.json`; TS types regenerated.

## Test results (actual, re-run 2026-12-08 during Phase 4)
- Backend `pytest`: 89 passed, 3 deselected (on this branch: 88; the 89th is the Phase 4 cookie test).
- Real Compellio `pytest -m compellio`: 3 passed (publish v1 → event → v2 → both VERIFIED, Registry copy MATCH → tamper MISMATCH).
- Frontend: vue-tsc OK, vitest 26 passed, vite build OK. ruff, mypy strict, `alembic check` clean.
- Live journey on the real chain in the browser: PASS (one UI refresh bug found and fixed).

## Compellio evidence
Phase 1 proof (0 failures) and hazards KI-02 (201 without on-chain write) and KI-07 (API version ≠ on-chain index) are handled and tested: [COMPELLIO_SMOKE_TEST.md](../testing/COMPELLIO_SMOKE_TEST.md).

## Known limitations
Revocation and evidence upload (P1) not built. Reconciliation is manual. Public verify is not rate-limited (KI-13). Local Anvil chain run by us (not independent). ADR-005/006 still Proposed. Developer B has not reviewed the UI and Albanian copy.

## Remaining Phase 4+ work
Integrated deployment is in the follow-up PR `feature/phase-4-deployment`. Physical phone QR scan, accessibility pass and Playwright (T-B05); research R-01…R-03; report and adoption plan (T-S06); video (T-S07).

🤖 Generated with [Claude Code](https://claude.com/claude-code)
