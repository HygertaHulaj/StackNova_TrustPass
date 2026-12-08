# Phase 1 — Compellio Proof of Integration and Repository Foundation

**Date:** 2026-12-08. **Status: COMPLETE** for the gate criteria (see the end). Some parallel work is still open: T-S03 contract review and Developer B's own environment audit.

## Done
- **Real Compellio proof** on the unmodified upstream compose: register, read, update, historical versions, on-chain checksum, tamper mismatch, key reordering, Unicode, error codes, profiles, concurrency, chain-down behaviour, restarts, and image pinning. 0 failures. See [COMPELLIO_SMOKE_TEST.md](../testing/COMPELLIO_SMOKE_TEST.md).
- **Three hazards reproduced and designed around:** the Registry hashes the raw body (KI-01), PUT returns 201 while the on-chain push fails (KI-02), and API versions and on-chain indexes drift apart afterwards (KI-07). Also: parallel POSTs **lost an index entry** (KI-06). ADR-003 was revised and accepted: store `onchain_index` per version and verify on-chain after every write.
- **Compellio adapter** `backend/app/integrations/compellio/`: `registry.py` (HTTPX, splits failures into unavailable, ambiguous and rejected), `blockchain.py` (web3 read-only, DCAPv2 ABI with all 11 selectors matched against the deployed bytecode), `canonicalize.py` (RFC 8785), `tar_id.py`, `anchoring.py` (the write protocol), `verification.py` (VERIFIED, MISMATCH, UNAVAILABLE, NOT_REGISTERED, INVALID_PROOF).
- **Passport schema v1** + furniture extension + item, batch and model examples, validated in tests. See [PASSPORT_SCHEMA.md](../architecture/PASSPORT_SCHEMA.md) and [IDENTIFIER_STRATEGY.md](../architecture/IDENTIFIER_STRATEGY.md) (including the XK policy).
- **Backend foundation:** FastAPI app factory, settings, RFC 9457 errors (no stack-trace leaks), request-ID middleware, `/health/live`, a real `/health/ready`, and `export_openapi` (with `--check`) → `contracts/openapi/openapi.json`.
- **`compose.dev.yaml`:** Postgres 17.12, anvil and dcap-web v0.0.9, all pinned by digest, bound to 127.0.0.1, with health checks.
- **Frontend foundation (T-B01, done on Developer B's behalf):** Vue 3 + TS strict + Vite 8 + Tailwind 4 + router + Pinia + TanStack Query + vue-i18n (sq/en), with layouts, design tokens (contrast checked), an API client with problem+json, types generated from OpenAPI, and tests.

## Decisions made in Phase 1
- ADR-003 accepted with the `onchain_index` revision.
- Run `openapi-typescript` through npx because of a TS peer conflict.
- Add a darker accent colour, `accent-strong`, for accessibility.
- The payload includes `publicationId` (for reconciliation) and `previousChecksum` (hash-chaining the versions).

## Phase 1 gate

| Criterion | Status | Evidence |
|---|---|---|
| A real TAR can be registered | ✅ | CP-03 |
| A real TAR can be retrieved | ✅ | CP-04 |
| Version update works | ✅ | CP-05 |
| Historical version works | ✅ | CP-06 |
| A real blockchain checksum can be read | ✅ | CP-08 |
| The original payload verifies | ✅ | CP-09, integration test |
| A modified payload fails | ✅ | CP-11, integration test |
| Persistence tested | ✅ | CP-15 (graceful), CP-16 (kill, survived once) |
| Unresolved integration blockers documented | ✅ | KNOWN_ISSUES KI-01…09; none blocks the MVP |

## Not done / open
- T-S03: OpenAPI v1 for products, passports and public endpoints. Phase 2 starts it; freeze Wed 18:00.
- Developer B: environment audit on their machine; review of the frontend foundation and design tokens.
- Q-01…Q-05 (template, submission channel, repository access, residency, support channel) are still unanswered.
- Nothing is committed. The repository still has no commits.
