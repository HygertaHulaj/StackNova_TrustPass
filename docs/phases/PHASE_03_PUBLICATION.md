# Phase 3 report: publication, public passport, verification

**Date:** 2026-12-08. **Branch:** `feature/phase-3-publication` (from `feature/phase-2-products`, committed, not pushed). **Status:** complete; gate approved by the team on 2026-12-08.

## Gate: the full journey works on the real Registry and chain

| Step | Evidence | Result |
|---|---|---|
| Publish v1 (`POST /TAR`) through the single worker, verified on-chain before success | Live: worker log `POST /api/v1/TAR 201` → SUCCEEDED; `test_real_publish_update_verify_tamper` (real dcap-web + Anvil) | PASS |
| Lifecycle event added and published as v2 (`PUT /TAR/{id}`) | Live: REPAIRED event → v2 SUCCEEDED; real test | PASS |
| v1 stays readable and VERIFIED | Live `/p/TP-JY7815M6W1?version=1` → Verified; real test | PASS |
| Public page without login, mobile, sq + en | Live at 375 px; Albanian switch | PASS |
| Verify shows checksums, TAR ID, chain, contract, index | Verification card details | PASS |
| Registry's off-chain copy matches | `registryCopy: MATCH` (real test) | PASS |
| Tamper demo shows MISMATCH; the record stays VERIFIED | Live and real test | PASS |
| QR PNG/SVG with a stable URL | Endpoints and UI; **not scanned with a phone yet** (see limitations) | PARTIAL |
| Registry writes are serial | Second worker refuses to start (advisory lock), exit 1, live | PASS |

## Hazards covered by tests (fakes model the observed dcap-web behaviour)
Chain down before the write → FAILED, nothing sent. KI-02 silent push failure → FAILED `REGISTRY_ONCHAIN_DIVERGENCE`, previous version stays current. KI-07 → stored `registryVersion 3 / onchainIndex 1` and still VERIFIED. Lost response → UNKNOWN, publishing blocked, no retry; reconcile finds it → SUCCEEDED. 5xx with no write → UNKNOWN → reconcile → FAILED `NOT_IN_REGISTRY`. Worker crash → UNKNOWN `WORKER_INTERRUPTED`. Immutability trigger blocks UPDATE and DELETE. Drafts never leak to public endpoints. Cross-organisation 404.

## What was built
- **DB:** migration 0002: `lifecycle_events`, `passports`, `publication_jobs`, `passport_versions` (+ trigger, partial unique index) ([DATABASE_DESIGN.md](../database/DATABASE_DESIGN.md)).
- **Backend:** payload builder (schema v1, JCS, hash chain via `previousChecksum`), publish request (freeze + queue), worker `python -m app.workers.publication` (advisory lock, SKIP LOCKED, FAILED vs UNKNOWN by whether the request was sent), reconciliation, lifecycle events, public passport/verify/tamper/QR endpoints ([PUBLICATION_API.md](../api/PUBLICATION_API.md)).
- **Frontend:** publish panel (blocked reasons, polling, never shows success before SUCCEEDED, UNKNOWN + "check the registry"), lifecycle events, version table with QR; catalogue passport column; public passport page (auto-verify, plain-language result + technical details, materials, care/repair/recycling, history, version switcher, tamper demo, QR).

**Bug found in the live run and fixed:** after adding an event the publish panel still said "no changes" until reload (now refetches on every revision change).

## Not done / limitations
- **Phone QR scan not done:** the QR encodes `PUBLIC_APP_URL`, which is `http://localhost:5173` in dev, so a phone cannot open it. Set it to the machine's LAN address or the integrated deployment URL (T-A08/T-B05) and scan on a real device.
- Revocation (P1) not built. Evidence upload (P1) not built.
- Reconciliation is a manual button (by design, ADR-006); there is no automatic sweep.
- The public verify endpoint has no rate limit (each call does a few RPC reads and one Registry GET).
- The local Anvil chain is run by us and is not independent (stated on the page and in ARCHITECTURE.md).
- Playwright E2E and the accessibility pass are still T-B05. Developer B has not reviewed the new UI or the Albanian copy.
- ADR-005 and ADR-006 are implemented but still marked "Proposed" (acceptance is a human decision).
