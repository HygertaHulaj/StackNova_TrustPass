# MVP Scope

## The constraint that drives everything

The deadline is **Sun 13 Dec 2026, 23:59 CET**. Phase 0 is on **Tue 8 Dec**, so there are about **5.5 working days** for two developers. The official brief says "a working PoC takes a couple of days". Judging gives **70 % to working Registry API use that matches the report** and **30 % to the adoption plan**.

The project brief describes a production-grade platform: 15 tables, full RBAC, evidence review, lifecycle approvals, backups, CI, and about 120 documents. **That does not fit in 5.5 days.** We keep the brief's architecture where it is cheap, and cut or defer the rest (ADR-008). Every deferred item stays in the roadmap as P1 or P2.

## P0: must be in the demo (it gets the submission scored)

| # | Capability | Covers |
|---|---|---|
| P0-1 | Real Compellio Registry and Anvil running through Docker Compose | REQ-03, REQ-04 |
| P0-2 | Manufacturer login (seeded synthetic accounts, Argon2id, cookie JWT) | REQ-01 |
| P0-3 | Create and edit a product draft: identity, **origin** (country, facility, city), **composition** (materials in basis points, validated to 100 %), warranty, repair and recycling instructions in sq and en | REQ-01, REQ-02 |
| P0-4 | Publish: build passport JSON, canonicalise with JCS, compute the SHA-256 checksum, queue a job, let a single worker call `POST /TAR`, then **verify independently on-chain** before marking success | REQ-03, REQ-05 |
| P0-5 | Update: a new passport version through `PUT /TAR/{id}`. The previous version stays readable. | REQ-06 |
| P0-6 | **Lifecycle event** (for example REPAIRED or INSPECTED) added to a product and published as the next version | REQ-02 (lifecycle) |
| P0-7 | Public passport page `/p/{publicId}`, no login, mobile-first, Albanian and English | REQ-07 |
| P0-8 | Stable QR code (PNG and SVG) that encodes `PUBLIC_APP_URL/p/{publicId}` | REQ-07 |
| P0-9 | Public **Verify** view: calculated checksum vs on-chain `getChecksum`, TAR ID, chain, contract, version | REQ-08 |
| P0-10 | Version history on the public page; each historical version can be verified | REQ-06, REQ-08 |
| P0-11 | Tamper demonstration: edit a copy in the browser or through the API, recompute, show **MISMATCH**. The registered record is never touched. | REQ-08 |
| P0-12 | Report (≤4 pages, Compellio template), 2-minute video, repository access | SUB-1…3 |
| P0-13 | Adoption plan: target user (Kosovo furniture exporters), buyer, channel (Kosovo Wood Processors Association), pilot proposal. **No invented partnerships.** | REQ-09 |

## P1: only if P0 is stable by Fri 11 Dec evening

- Evidence upload: PDF or image certificate, stored with a SHA-256, visibility public or private, and included in the passport as `{title, issuer, sha256}`.
- A Compellio **TAR profile** for DPP furniture: one profile TAR per environment, referenced in the payload's `@context`.
- Revocation (a new version with `status: REVOKED`).
- Dashboard counters (real data only), printable QR label.
- Integrated `compose.yaml` with Nginx serving the built frontend and proxying `/api`.
- Minimal CI: ruff, pytest, vue-tsc, vitest.

## P2: future work (mentioned in the report as roadmap only)

Multi-organisation partner roles, lifecycle approval workflows, GS1 Digital Link resolver, EPCIS, Verifiable Credentials, ERP and CSV import, Etherlink testnet deployment, backup and restore automation, full ESPR delegated-act data sets, analytics, refresh-token rotation, rate limiting beyond the basics.

## Explicitly out of scope

BCBCTI, STIX, TAXII, cryptocurrency payments, tokens, NFTs, custom blockchains, custom Solidity contracts, MetaMask or any wallet for end users, mainnet.

## Passport granularity decision (ADR-004)

**One passport per product record.** The record carries a `granularity` field (`MODEL`, `BATCH` or `ITEM`) and an optional batch or serial identifier. The demo uses **ITEM**: one handmade table with a serial number, the most convincing case for "this specific product". There is no separate `product_units` table in the MVP. It returns in P2 to support many items under one model.

## Cut-line rule

If a P0 item is at risk on **Sat 12 Dec 12:00 CET**, freeze features and spend the remaining time on the end-to-end demo, the report and the video.
