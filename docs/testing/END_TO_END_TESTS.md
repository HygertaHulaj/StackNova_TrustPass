# End-to-end journey test (T-S05)

**Run:** 2026-12-11, integrated demo stack (`compose.yaml`, http://localhost:8080): nginx → FastAPI API + publication worker → PostgreSQL, Compellio Registry `dcap-web v0.0.9`, Anvil (chain 31337). Nothing mocked.
**Code:** branch `feature/ux-demo-polish` working tree on top of `248fa3a`.
**Steps:** the project brief's §75 list is not in the repository. The 13 steps below are derived from the mandatory requirements REQ-01…REQ-08 and SEC-01 (docs/REQUIREMENTS_TRACEABILITY.md). Each step names the evidence it was checked with.
**Statuses:** PASS, FAIL, BLOCKED, NOT_RUN (docs/testing/TEST_RESULTS.md). A step is PASS only when it was run in this session.

## Evidence used
- **PW**: `npm run e2e` (Playwright, installed Chrome, 1 worker, no retries) → **18 passed** (55.6 s). Product created by the run: public ID `TP-WCBDRNTWCZ`, TAR `urn:tar:eip155.31337:0x1613beb3b2c4f22ee086b2b38c1476a3ce7f78e8`. The two earlier runs that day failed on test selectors, not on the product (see "Failures fixed"). Each of those runs had published a real E2E product.
- **SC**: `python -m app.scripts.demo_showcase` (API path, see docs/database/SEED_DATA.md) followed by `GET /api/v1/public/passports/{id}/verify` for every version.
- **CAST**: `cast call <contract> "getChecksum(uint256)(bytes32)" 1` run directly against Anvil.

## Results

| # | Step | Requirement | Evidence | Result |
|---|---|---|---|---|
| 1 | The integrated stack starts and is healthy | REQ-04 | `docker compose ps`: postgres, ethereum, api healthy; registry-api, worker up; web healthy; http://localhost:8080 returns 200 | PASS |
| 2 | A manufacturer signs in | REQ-01 | PW 1 | PASS |
| 3 | Creates a draft with origin, composition summing to 100 %, care, repair and recycling texts | REQ-01, REQ-02 | PW 1 (UI wizard); SC (5 products through the API) | PASS |
| 4 | The readiness check blocks an incomplete draft and passes a complete one | REQ-01 | PW 1 passes Review. SC: the first run **stopped** at the bookshelf because readiness reported `REPAIR_MISSING`, then published it after the text was added | PASS |
| 5 | Publishing registers a TAR with the Compellio Registry (`POST /api/v1/TAR`), and confirms it on-chain | REQ-03, REQ-05 | PW 1: the UI shows "Version 1 is published and verified on the blockchain" (shown only after the worker's on-chain check) and a public `/p/TP-…` link | PASS |
| 6 | An anonymous buyer opens the public page and sees the real on-chain result and the QR | REQ-07, REQ-08 | PW 2 (no cookie: "Verified", version 1, technical details with SHA-256, QR image) and access test 9; verify API for `TP-WCBDRNTWCZ` v1 = `VERIFIED`, registry copy `MATCH`, on-chain index 0 | PASS |
| 7 | A lifecycle event is published as version 2 (`PUT /api/v1/TAR/{id}`) | REQ-02, REQ-06 | PW 3; verify API v2 = `VERIFIED`, `MATCH`, on-chain index 1, same TAR | PASS |
| 8 | The older version stays readable and verifiable | REQ-06 | PW 4 ("version history, older version still verified") | PASS |
| 9 | A changed copy fails verification (tamper) | REQ-05, REQ-08 | PW 4 ("tamper mismatch") | PASS |
| 10 | The independent chain read matches the page | REQ-05 | CAST on the oak table (`TP-AW62GJEGR1`, v2, index 1) returned `0x0eb3a23f…86811ea`, the same as the page's "Fingerprint stored on the blockchain" | PASS |
| 11 | Evidence documents and revocation are anchored as versions | REQ-02, REQ-06 | SC: oak table with 2 public documents (v1, v2); bed revoked as v2; all 6 versions `VERIFIED`/`MATCH`. Not covered by Playwright | PASS |
| 12 | Access control: anonymous → 401/sign-in, viewer cannot publish, another organisation gets "not found" | SEC, ADR-007 | PW 8, 10, 11, 12 | PASS |
| 13 | A buyer on a phone: the QR opens the passport and verifies | REQ-07, MOB-01 | PW 13–18: Pixel 7 emulation, verified, no horizontal scroll at 320–768 px. **Physical scan with a real phone: NOT_RUN** | PASS (emulated) / **NOT_RUN** (physical) |

Also in the Playwright run: keyboard-only sign-in, one `h1` and ordered headings, status announced to screen readers, `lang` follows the language switcher, every editor control labelled (a11y tests 5–7).

## Failures fixed during this session
| Run | Failure | Cause | Fix |
|---|---|---|---|
| 1 | `journey.spec.ts:71` strict-mode violation: two "Open the public passport" links | The new publish success card adds a second link | Test scoped to `getByTestId('publish-success')` |
| 2 | `journey.spec.ts:105` strict-mode violation: two "in version 2" texts | The publish progress text also contains it | Test scoped to the Lifecycle events region, exact match |

Both were test selectors broken by the UX changes, not product defects. Each failed run had already published a real E2E product (KI-17).

## Not covered
- Physical phone scan (step 13): needs a person with a phone on the same Wi-Fi. Record model, OS, browser and the result in TEST_RESULTS.
- Two simultaneous publish requests are processed one after the other (REQ-04 / KI-06): proven in Phase 1/3 tests (CP-17), not re-run here.
- Registry or chain outage during a publish (FAILED/UNKNOWN jobs, KI-02): covered by backend unit tests with a mocked Registry and the Phase 1 CP-13 tests, not re-run here.
