# Requirements Traceability Matrix

Sources: **CH** = Challenge 2 PDF v1.2 (1 page). **GS** = Getting Started guide v1.1 (page given). **BR** = project brief (internal; it does not override official sources).
Owner: **A** = Developer A (backend, infra), **B** = Developer B (frontend), **AB** = both.
Status values: NOT_STARTED, IN_PROGRESS, DONE, BLOCKED.

| ID | Requirement (original wording, condensed) | Source | M/O | Proposed implementation | Owner | Phase | Acceptance criteria | Test ref | Status |
|---|---|---|---|---|---|---|---|---|---|
| REQ-01 | "how a manufacturer creates the passport" | CH p1 | **M** | Login, product draft wizard, publish button | AB | 2–3 | A seeded manufacturer creates and publishes a passport in the UI | E2E-01 | DONE (Phase 2–3) |
| REQ-02 | Record "origin, composition, lifecycle **or** compliance data" | CH p1 | **M** (at least one; we do origin, composition and lifecycle; compliance is P1) | Payload sections `origin`, `composition`, `lifecycleEvents`, `circularity` | AB | 2–3 | The published payload contains a validated origin, composition that sums to 100 % and at least one lifecycle event in v2 | API-05, E2E-01 | DONE (origin, composition, lifecycle) |
| REQ-03 | "creates and manages DPPs **through the Compellio Registry API**" | CH p1 | **M** (no score without it) | `POST /api/v1/TAR` on publish, `PUT` on update | A | 1, 3 | A real TAR ID is stored and `GET /TAR/{id}` returns our payload | CP-03, CP-04 | DONE (real POST/PUT TAR, Phase 3–4) |
| REQ-04 | Registry runs locally with Docker; "one TAR at a time" | GS p1 (steps 1–2, Good to know) | **M** | Compose with upstream images; one worker plus an advisory lock | A | 1, 3 | Two simultaneous publish requests are processed one after the other | CP-01, PUB-03 | DONE (compose.yaml; single worker tested) |
| REQ-05 | Verify: `SHA-256(JCS(payload)) = getChecksum(version)` | GS p1 step 5 | **M** (it is how a buyer "trusts") | RFC 8785 library + web3.py read of DCAPv2 | A | 1, 3 | Original returns VERIFIED; a modified copy returns MISMATCH | CP-08…CP-12 | DONE (incl. independent `cast` read, Phase 4) |
| REQ-06 | "An update adds a new version. Every earlier version stays readable." | GS p1 step 4 | **M** ("manages") | `PUT /TAR/{id}`; immutable `passport_versions`; public history | AB | 3 | v1 and v2 can both be retrieved and verified after an update | CP-05…CP-07, E2E-02 | DONE (v1 stays VERIFIED) |
| REQ-07 | "how a buyer, regulator or recycler **reads**" | CH p1 | **M** | Public page `/p/{publicId}`, no login, QR | B (+A API) | 3 | Scanning the QR on a phone on the same LAN opens the passport | E2E-03, MOB-01 | IN_PROGRESS (public page DONE; E2E incl. Pixel 7 emulation PASS; physical phone scan NOT_RUN) |
| REQ-08 | "…and **trusts** the information" | CH p1 | **M** | Verify panel with technical details; tamper demonstration | AB | 3 | The UI shows the real backend result; the tamper demo shows MISMATCH | E2E-04 | DONE (verify card + tamper demo) |
| REQ-09 | Plan to adoption (30 %): "a real user and buyer, and a way to reach them" | CH p1 | **M** | `docs/business/ADOPTION_PLAN.md`, report section | AB | 4–6 | Named segment, buyer, channel, pilot plan, all sourced and nothing invented | — | NOT_STARTED |
| REQ-10 | PoC must "match the report" | CH p1 | **M** | The report only claims features that appear in the demo | AB | 6 | Each claim in the report maps to a demo step | REL-01 | IN_PROGRESS (report not written) |
| SUB-1 | Report ≤4 pages on Compellio's template | CH p1 | **M** | `docs/COMPETITION_REPORT_DRAFT.md` → template | AB | 6 | ≤4 pages, template used | REL-02 | BLOCKED (template not found, Q-01) |
| SUB-2 | Code repository (if private, give Compellio access) | CH p1 | **M** | GitHub repository | AB | 6 | Compellio can open the repository | REL-03 | BLOCKED (Q-02) |
| SUB-3 | Demo video, 2 minutes | CH p1 | **M** | `docs/DEMO_SCRIPT.md` | AB | 6 | ≤2:00 and shows only working features | REL-04 | NOT_STARTED |
| SUB-4 | Submit by 13 Dec 2026, 23:59 CET | CH p1 | **M** | Submit on 13 Dec by 18:00 CET at the latest | AB | 6 | Submission confirmation received | — | BLOCKED (channel unknown, Q-03) |
| ELIG-1 | Team members are registered residents of Kosovo; one challenge per team | CH p1 | **M** | Team confirms | AB | 0 | Confirmed in writing | — | NOT_STARTED |
| OPT-01 | TAR Profiles via `@context` ("in the Compellio model a record points to a profile") | GS p1, p3 | O (recommended) | DPP profile TAR, created by an init script for each environment | A | 4 (P1) | The payload `@context` holds the profile TAR ID; the profile can be read | CP-14 | NOT_STARTED |
| OPT-02 | Test on a live network (Etherlink Shadownet) | GS p1 step 6 | O | P2 only, with a new wallet, after approval | A | — | — | — | DEFERRED |
| SEC-01 | Registry has "No authentication: keep it private" | GS p2 | **M** (security) | Registry only on the internal Docker network in the integrated compose | A | 5 | The Registry port is not published in `compose.yaml` | SEC-03 | DONE (Registry not published in compose.yaml) |
| SEC-02 | "Keep your private key out of your repository" | GS p3 | **M** | `.env` is git-ignored; only the Registry receives the key | A | 1 | `git grep` finds no key except the documented public Anvil key in the dev example | SEC-04 | DONE (key only in .env/compose default = public Anvil key; no real key in Git) |

The test references point to IDs that [docs/testing/TEST_CASES.md](testing/) will define in Phase 1–3. CP-* are the Compellio proof tests listed in [PHASE_00_RESEARCH.md](phases/PHASE_00_RESEARCH.md#phase-1-compellio-proof-plan).
