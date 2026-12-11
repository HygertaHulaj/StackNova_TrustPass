# TrustPass: verifiable Digital Product Passports for Kosovo furniture makers

*BlockJump Innovation Challenge 2: Digital Product Passports. Report draft (T-S06), 2026-12-11.*
*Team: [team name, members]. Repository: [link]. Demo video: [link].*

> **Draft status.** Compellio's report template has not been found (Q-01), so this draft uses a plain structure and is about 4 pages of text. Move it into the template before submission. Every statement about the software maps to a demo scene or a test (Annex A). Market facts are sourced in `docs/research/` (R-01 ESPR, R-02 competitors, R-03 Kosovo market).

## 1. Problem and users

Kosovo's wood and furniture sector is export-led. It had about 8,600 employees (8,647 in 2023) and about €82 million furniture turnover in 2023, and Germany and Switzerland are among its top destinations (R-03). EU buyers are starting to ask suppliers for structured product data. The EU Deforestation Regulation (EUDR) applies to large and medium operators from 30 December 2026 and to micro and small ones from 30 June 2027. Under the Ecodesign Regulation (ESPR), furniture has an indicative timeline of 2028 for product requirements, including a Digital Product Passport (R-01).

A small manufacturer can already send a PDF or put a web page behind a QR code. What a buyer cannot do is check that the data has not been changed since the manufacturer published it. TrustPass addresses exactly that:

- **Manufacturer (user):** creates a passport from product data they already have: origin, materials, care, repair, recycling, documents and lifecycle events. They publish it and print a QR label.
- **Buyer, repairer, recycler or regulator (reader):** scans the QR code with any phone, with no app or account, and reads the passport in Albanian or English. They can **check it against the blockchain themselves**.

## 2. What we built

A working proof of concept that runs with one command (`docker compose up -d --build --wait`):

| Part | What it does |
|---|---|
| Manufacturer workspace | Sign-in with Owner, Editor and Viewer roles; a 5-step product editor (identity, origin and facility, materials, care and circularity, review) with a readiness check; evidence documents (PDF, PNG or JPEG; public or private); lifecycle events; publish, update and revoke; QR labels; lists of passports, certificates (with expiry warnings) and activity |
| Public passport `/p/{id}` | Bilingual (sq/en), works on phones without login. Shows the product, origin, materials, care and repair, documents, a product journey (versions and events) and a **live blockchain verification** with both fingerprints side by side. It includes a "change the data" test that shows a tampered copy failing |
| Backend | FastAPI API plus a separate publication worker, PostgreSQL, Alembic, Argon2id passwords, HttpOnly SameSite=Strict session cookie, every private query scoped to the organisation |
| Blockchain layer | The upstream **Compellio Registry** (`dcap-web v0.0.9`) on an Anvil chain (id 31337). The Registry deploys one DCAPv2 contract per passport. The TrustPass backend holds no signing key |

The passport payload has these sections: `product`, `manufacturer`, `composition`, `circularity`, `lifecycleEvents`, `complianceEvidence`, `status`. Each version also carries `previousChecksum`, which links it to the version before.

## 3. How we use the Compellio Registry API

This is the core of the work. We built it from the Getting Started guide and checked it with our own experiments against the real Registry (Phase 1, `docs/testing/COMPELLIO_SMOKE_TEST.md`).

| Action | Registry / chain call | When |
|---|---|---|
| Register a new passport | `POST /api/v1/TAR`. The body is the passport serialised with **RFC 8785 (JCS)** | First publication |
| Publish a new version (update, new lifecycle event, document, revocation) | `PUT /api/v1/TAR/{tarId}` with the JCS bytes | Every later publication |
| Confirm on-chain | `totalVersions()` and `getChecksum(uint256)` on the passport's DCAPv2 contract, read over JSON-RPC by our backend | After every write |
| Compare with the Registry's stored copy | `GET /api/v1/TAR/version/raw/{tarId}:{version}` | Every public verification |
| Recover an unclear write | `POST /api/v1/TAR/find` with the publication ID stored in the payload | Reconciling a job left UNKNOWN (`POST /publication-jobs/{id}/reconcile`) |

**Anchoring protocol (ADR-003).** For each publication the worker:
1. reads `T = totalVersions()` (0 for a new TAR);
2. sends the JCS bytes and requires HTTP 201 with `checksum == SHA-256(JCS(payload))`;
3. requires `totalVersions() == T + 1` **and** `getChecksum(T) ==` our checksum;
4. stores both numbers: the Registry version and the on-chain index `T`.

Only then does the version become public.

**Why we needed that protocol.** Our Phase 1 experiments reproduced four behaviours of the Registry that a naive integration would get wrong:
- It hashes the **raw request body**, so we always send canonical bytes (KI-01).
- With the chain down, a `PUT` can still return **201 with no on-chain version** (KI-02).
- After such a failure the API version and the on-chain index **drift apart** permanently (KI-07). That is why we store the on-chain index per version instead of deriving it from the API version.
- **Parallel** `POST` requests lose index entries (KI-06), so a single worker publishes one job at a time under a database advisory lock, and the API process never writes to the Registry.

A timeout after the request was sent marks the job **UNKNOWN** and it is never retried automatically, so the same version cannot be anchored twice by accident. Revocation is a new anchored version with `status: REVOKED`, because Registry `DELETE` is a no-op (KI-04). Earlier versions stay verifiable.

**Verification a buyer can repeat.** The public page recomputes `SHA-256(JCS(payload))` of exactly what it shows. It reads `getChecksum(onchainIndex)` from the chain, compares the two, and also compares with the Registry's stored copy. The result is one of VERIFIED, MISMATCH, UNAVAILABLE, NOT_REGISTERED or INVALID_PROOF, and the page always shows the real backend result. Anyone with RPC access can repeat the chain read: in the demo we run `cast call … getChecksum` in a terminal, and it returns the same 32 bytes the page shows.

## 4. What "verified" means, and what it does not

A match proves that the data shown is **exactly what the manufacturer published and has not changed since**. Old versions stay checkable, and revocation is visible. It does **not** prove that the declarations are true, that the physical item is genuine, or that the product complies with any regulation. Documents are marked "declared by the manufacturer; TrustPass does not check them with the issuer". Organisations are shown as self-declared. The page states all of this to the reader.

## 5. Evidence that it works

All results are from runs on 2026-12-11 against the integrated stack: the real Registry and the Anvil chain, with nothing mocked (`docs/testing/TEST_RESULTS.md`, `docs/testing/END_TO_END_TESTS.md`).

| Check | Result |
|---|---|
| Playwright end-to-end (create → publish v1 → anonymous verify → lifecycle event v2 → old version still verified → tamper fails → roles and tenant isolation → phone layouts 320–768 px → keyboard and screen-reader checks) | **18 / 18 passed** |
| Demo dataset built through the API (5 products, 2 updates, 1 revocation, 3 documents) | 6 publication jobs SUCCEEDED (4 first publications, 1 update, 1 revocation); all 6 published versions **VERIFIED**, Registry copy **MATCH** |
| Independent chain read with `cast call getChecksum` | Same checksum as the public page |
| Backend tests (unit, with a mocked Registry, plus database tests) | 98 passed (`-m "not compellio"`) |
| Frontend type check and unit tests | `vue-tsc` clean, 34 passed |

**Not yet done:** a scan with a physical phone (phone emulation passes), and Compellio TAR profiles via `@context` (optional, OPT-01).

## 6. Limits of the proof of concept

- It runs on a **local test chain** (Anvil 31337). A public test network is the next step and needs a new wallet, never the public Anvil key.
- The Registry has no authentication (KI-05), so it sits only on an internal Docker network. Only the worker writes to it, and the signing key exists only in the Registry container.
- One API process and one worker. That is enough for a pilot, not for scale. Public verification is not rate-limited yet (KI-13).
- All demo data is synthetic. No real manufacturer, product or certificate is represented.

## 7. Plan to adoption (summary of `docs/business/ADOPTION_PLAN.md`)

**User:** export-oriented Kosovo furniture manufacturers (solid wood, kitchen, office), most likely the owner or the export/quality manager. **Reader:** their EU and Swiss importers, retailers and project buyers, and later repairers and recyclers. **Payer (proposed):** the manufacturer, through a subscription per active product. The pilot is free.

**Channel:** the Kosovo wood processors' association (SHPDK/AWPK), which already organises export missions (Lausanne, October 2026: 23 manufacturers) and is recruiting exhibitors for the Stockholm Furniture Fair, 9–12 February 2027 (R-03). **No partnership exists yet.** These are the steps we propose:

| When | Step | Success measure |
|---|---|---|
| After 17 Dec 2026 | Contact SHPDK and offer a 20-minute demo | Meeting held |
| Jan 2027 | Members' briefing on DPP and EUDR basics; ask for 3–5 volunteer manufacturers | Volunteers |
| Jan–Feb 2027 | Pilot: 2–5 real products each, data entered together with them, QR labels printed | Passports verified; time per passport |
| 9–12 Feb 2027 | Pilot exhibitors show the QR codes to buyers in Stockholm | Buyer scans and verification results |
| Mar–Q2 2027 | Interviews with the firms and at least 3 of their buyers; then go/no-go for a public test network | Willingness to pay; missing fields |

**Why TrustPass and not a generic DPP tool:** the general-purpose DPP SaaS tools we reviewed target EU SMEs. None of the pages we read state Albanian support or verification that the reader can run independently on-chain (R-02). We cannot compete on price. Our case is verifiability and local fit.

## Annex A: report claim → demo scene → test

| Claim | Demo video (`docs/demo/DEMO_SCRIPT.md`) | Test |
|---|---|---|
| A buyer opens a passport from a QR code with no app or account | 0:00–0:10 | E2E step 6 (PW 2); physical scan NOT_RUN |
| On-chain verification with SHA-256 over JCS and `getChecksum` | 0:10–0:32 | E2E steps 6–8 |
| A changed copy fails | 0:32–0:45 | E2E step 9 |
| A manufacturer publishes through the Compellio Registry; only confirmed versions go public | 0:45–1:15 | E2E steps 2–5 |
| Updates are new versions of the same TAR; old versions stay verifiable | 1:15–1:35 | E2E steps 7–8, 11 |
| Revocation is an anchored version | 1:15–1:35 | E2E step 11 |
| The chain can be read independently | 1:35–1:45 | E2E step 10 |
| Adoption plan | 1:45–2:00 | ADOPTION_PLAN.md (proposed, sourced) |
