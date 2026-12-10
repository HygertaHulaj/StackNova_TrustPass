# 2026-12-10: evidence documents, revocation, passport ID lookup (AI-assisted)

**Branch:** `feature/evidence-and-revocation` from `develop` (21f31d0). Not committed or pushed (waiting for approval).

## What was built
- **Evidence (P1-01):** table `evidence_documents` (migration `0003`, files stored in PostgreSQL, max 4 MiB, PDF/PNG/JPEG detected from the bytes). API in `backend/app/modules/evidence/`. PUBLIC documents go into the next published version as `complianceEvidence` (metadata + SHA-256, `reviewStatus: SELF_DECLARED`); PRIVATE ones never leave the organisation. Public file download only for hashes listed in a published version. Editor: `EvidenceDocuments.vue` (Step 5, under lifecycle events). Public page: "Certificates and evidence" with valid/expired state and an in-browser SHA-256 "Check a file".
- **Revocation:** `POST /products/{id}/revoke {reason}` queues the last published document with `status: REVOKED` as a new anchored version (no unpublished draft changes). Passport becomes REVOKED; re-publishing is blocked. Earlier versions stay VERIFIED. Editor: revoke button in the publish panel; public page: revoked banner.
- **ID lookup:** home page form accepts `TP-…` (any case) or a pasted passport link.
- Shared: `fakes` fixture moved from `test_publication.py` to `tests/db/conftest.py`; nginx allows 6 MB only on the evidence upload path; OpenAPI + `api.d.ts` regenerated; sq/en strings.

- **Sidebar pages (later the same day):** Passports, Certificates (expired / expiring within 60 days / valid), QR codes (printable labels, active passports), Activity (audit log, owners only), Organisation (profile + members, read-only). Backend: `backend/app/modules/workspace/` (4 GET endpoints, organisation-scoped). No new tables.

## Tests
See docs/testing/TEST_RESULTS.md (2026-12-10 rows). Real Registry/chain runs are NOT_RUN.

## Next
1. Developer A review (migration, shared contract `openapi.json`, nginx).
2. On a machine with Docker: `alembic upgrade head`, `pytest -m compellio`, publish a passport with a certificate and revoke it on the real chain; rebuild `compose.yaml` (`--build`) and rerun `acceptance_demo.py` + `npm run e2e`.
3. Commit, push, PR into `develop`.
