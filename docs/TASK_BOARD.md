# Task Board and Roadmap

Deadline: **Sun 13 Dec 2026, 23:59 CET.** Internal target: **submit by Sun 13 Dec 18:00 CET.**
Priority: P0 = scored MVP, P1 = competitive extra, P2 = future work.
Status values: TODO, DOING, DONE, BLOCKED.

## Day plan

| Day | Developer A (backend, infra) | Developer B (frontend, UX) | Shared | Gate |
|---|---|---|---|---|
| **Tue 8** | T-A01 Compellio proof (CP-01…18) | T-B01 Vue scaffold, design tokens, layouts, i18n | T-S01 approve Phase 0; T-S02 passport schema v1 | Phase 0 approved |
| **Wed 9** | T-A02 backend scaffold + DB + auth; T-A03 Compellio adapter + JCS + verify | T-B02 login, app shell, product wizard against the **example contract** | T-S03 OpenAPI v1 frozen by 18:00 | **Phase 1 gate: real TAR verified** |
| **Thu 10** | T-A04 product API; T-A05 publication job + worker | T-B03 public passport `/p/:id`, verify panel, QR page | T-S04 first end-to-end integration | |
| **Fri 11** | T-A06 versions/update + lifecycle events; T-A07 public, verify and QR APIs | T-B04 publication status, version history, tamper demo UI | T-S05 E2E run; R-01…R-03 research (time-boxed) | **Phase 3 gate: full journey works** |
| **Sat 12** | T-A08 integrated compose, persistence test, security checks; P1 items only if green | T-B05 mobile polish, phone QR test; P1 items only if green | T-S06 report draft, adoption plan; **12:00 feature freeze** | Phase 5 gate |
| **Sun 13** | Bug fixes only | Bug fixes only | T-S07 record video, final audit, submit by 18:00 | Submitted |

## Critical path

Official requirements ✅ → **T-A01 Compellio proof** → T-S02 schema → T-A02 DB and auth → T-A04 product API → T-A05 publication → T-A07 verification → T-B03 public QR passport → T-A06 version update → T-S05 E2E → T-A08 Docker → T-S07 submission.

**Work that runs in parallel without blocking:** T-B01, T-B02 (against example JSON and the OpenAPI draft), R-01…R-03 research, and the report skeleton.

## Tasks

| ID | Description | Owner | Phase | Pri | Depends on | Branch | Acceptance criteria | Status | PR |
|---|---|---|---|---|---|---|---|---|---|
| T-S01 | Review and approve the Phase 0 docs, confirm names, licence and open questions Q-01…Q-05 | AB | 0 | P0 | — | — | Approval recorded in HANDOVER | DOING (Phase 0 approved; names, licence and Q-01…05 open) | |
| T-A01 | Compellio proof CP-01…CP-18 with upstream compose; scripts in `infrastructure/compellio/`; results in `docs/testing/COMPELLIO_SMOKE_TEST.md` | A | 1 | P0 | Docker running | `feature/compellio-integration` | CP-03, 05, 06, 08, 09, 11 and 15 PASS on a real chain | DONE | |
| T-S02 | Passport JSON Schema v1 + furniture extension + 3 examples (`contracts/schemas`, `contracts/examples`) | AB (A authors) | 1 | P0 | T-A01 C-2 result | `feature/passport-schema` | Examples validate; JCS checksum is stable | DONE (needs B review) | |
| T-S03 | OpenAPI v1 (`contracts/openapi/openapi.json`) exported from FastAPI stubs; TS types generated | A owns, B reviews | 1 | P0 | T-S02 | `feature/api-contract` | `npm run gen:api` gives types; both developers approve | DONE for Phase 2 endpoints (B review pending) | |
| T-B01 | Vue 3 + Vite + TS strict + Tailwind + router + vue-i18n (sq/en) + TanStack Query; layouts; design tokens (#145A49 etc., contrast checked) | B | 1 | P0 | — | `feature/frontend-foundation` | `npm run build`, `vue-tsc` and `vitest` pass | DONE (built by A + AI; B to review) | |
| T-A02 | Backend scaffold ✅, config ✅, RFC 9457 errors ✅, DB models + Alembic (users, organizations, memberships, products, product_materials, product_translations, lifecycle_events, passports, passport_versions, publication_jobs, audit_logs), seed data, Argon2id + cookie JWT login | A | 2 | P0 | T-S02 | `feature/backend-foundation` | Migration on a fresh DB; login test; cross-org access test returns 404 | DONE for users…audit_logs; passport/publication tables move to T-A05 | |
| T-A03 | `integrations/compellio`: registry client, TAR ID parser, JCS + sha256, web3 reader (DCAPv2 ABI), unit and real integration tests | A | 1–3 | P0 | T-A01 | `feature/compellio-adapter` | Real test: register → verify VERIFIED; modified copy gives MISMATCH | DONE | |
| T-B02 | Login, app shell, product list, 4-step wizard (identity, origin, composition with live % total, circularity + review); draft saving | B | 2 | P0 | T-B01, T-S03 | `feature/frontend-product-wizard` | A draft can be created and edited against the real API | DONE (built by A + AI; B to review) | |
| T-A04 | Product CRUD, materials (basis points, 100 % on publish), translations, readiness validation, org-scoped authorisation | A | 2 | P0 | T-A02 | `feature/backend-products` | API tests for valid and invalid input and tenant isolation | DONE | |
| T-A05 | Publication: payload builder, job table, worker with SKIP LOCKED + advisory lock, verify-after-write, UNKNOWN handling, audit | A | 3 | P0 | T-A03, T-A04 | `feature/backend-publication` | Publish creates a real TAR; v1 is stored immutable; 2 concurrent publishes run one after the other | DONE | |
| T-B03 | Public passport `/p/:publicId` (mobile-first), verify panel (plain-language result plus expandable technical details), QR page (PNG/SVG download, print) | B | 3 | P0 | T-S03 | `feature/frontend-public-passport` | Phone on the LAN opens the passport from the QR | DONE except phone scan (needs reachable PUBLIC_APP_URL) | |
| T-A06 | Update flow (`PUT /TAR`), lifecycle events included in the next version, revoke (P1) | A | 3 | P0 | T-A05 | `feature/backend-versions` | v2 published; v1 still retrievable and VERIFIED | DONE; revoke built on `feature/evidence-and-revocation` (2026-12-10, not merged) | |
| T-A07 | Public APIs: passport, versions, verify (with statuses), QR PNG/SVG; tamper endpoint `POST /public/verify-payload` (stateless, compares a submitted payload with the chain) | A | 3 | P0 | T-A05 | `feature/backend-verification` | VERIFIED / MISMATCH / UNAVAILABLE all demonstrated | DONE | |
| T-B04 | Publication job status polling, version history, tamper demo UI, lifecycle event form | B | 3 | P0 | T-A05…07 | `feature/frontend-verification` | Never shows success before the job is SUCCEEDED | DONE (built by A + AI; reviewed in T-B05) | |
| T-A08 | Integrated `compose.yaml` (nginx, api, worker, postgres, registry, anvil; only nginx published), `.env.example`, persistence test (CP-15 through the app), secret checks | A | 5 | P0 | T-A07 | `feature/infrastructure-docker` | Fresh clone + `docker compose up` gives a working demo; data survives a restart | DONE except phone scan (T-B05); gate approved 2026-12-08; committed, not pushed | |
| T-B05 | Mobile and accessibility pass, Albanian copy review, physical QR scan test, Playwright happy path | B | 5 | P0 | T-B04 | `feature/frontend-polish` | MOB-01 PASS | DONE except physical phone scan, screen-reader pass and native Albanian review (audit: docs/frontend/UI_AUDIT_T-B05.md); approved 2026-12-08; committed, not pushed | |
| T-S05 | Full end-to-end journey test (13 steps of the brief §75), results in `docs/testing/END_TO_END_TESTS.md` | AB | 5 | P0 | all | — | All steps PASS or are documented | DONE (2026-12-11: docs/testing/END_TO_END_TESTS.md, 13 steps; 12 PASS, physical phone scan NOT_RUN) | |
| T-S06 | Report draft (≤4 pages), adoption plan, pilot proposal; **only claims that are true** | AB | 6 | P0 | R-01…03 | `docs/report` | Fits the Compellio template | DOING (report draft docs/COMPETITION_REPORT_DRAFT.md, ~1,770 words; Compellio template missing, Q-01) | |
| T-S07 | Demo script, 2-minute video, final audit, submission | AB | 6 | P0 | T-S05, T-S06 | — | Submitted before 18:00 CET Sun 13 | DOING (demo dataset ORG-DEMO-03 built and verified; script draft: docs/demo/DEMO_SCRIPT.md; not recorded) | |
| R-01 | ESPR and DPP regulatory alignment (EU 2024/1781 Art. 9–11), 2-hour time-box → `docs/research/ESPR_RESEARCH.md` | B | 4 | P0 (report) | — | `docs/research` | Sourced and not overclaimed | DONE (docs/research/ESPR_RESEARCH.md; ESPR article text not read, marked NOT VERIFIED) | |
| R-02 | Competitors (≥5) + differentiators, 2-hour time-box | B | 4 | P1 | — | `docs/research` | Every claim sourced | DONE (docs/research/COMPETITOR_RESEARCH.md) | |
| R-03 | Kosovo wood and furniture market + adoption channel (kosovowood.org), 2-hour time-box | A or B | 4 | P0 (30 %) | — | `docs/research` | No invented data or partners | DONE (docs/research/KOSOVO_MARKET_RESEARCH.md) | |
| P1-01 | Evidence upload (PDF/image, SHA-256, visibility) | A+B | 4 | P1 | T-S05 green | `feature/evidence-and-revocation` | PUBLIC document metadata + SHA-256 anchored in `complianceEvidence`; public download + in-browser file check; PRIVATE never public | DONE on branch (2026-12-10), not merged; real-stack run NOT_RUN | |
| P1-05 | Passport ID lookup on the home page (§14 "manually enter identifiers") | B | 4 | P1 | — | `feature/evidence-and-revocation` | `TP-…` or a pasted link opens `/p/{id}`; invalid input explained | DONE on branch (2026-12-10), not merged | |
| P1-02 | DPP TAR profile + init script (per environment) | A | 4 | P1 | CP-14 | | | TODO | |
| P1-03 | GitHub Actions: ruff, pytest (unit), vue-tsc, vitest, build | A | 5 | P1 | | | | TODO | |
| P1-04 | Dashboard counters (real data only) | B | 4 | P1 | | | | DONE (draft counts; publication counts in Phase 3) | |
