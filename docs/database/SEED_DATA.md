# Seed data (synthetic, development only)

`cd backend && .venv/Scripts/python -m app.scripts.seed` creates the rows below if they are missing (idempotent: a second run creates nothing).
All names are **synthetic**. `demo-furniture.example` is an RFC 2606 reserved domain that cannot receive email. No real manufacturer or person is represented.

| Organisation | Identifier |
|---|---|
| Demo Furniture Workshop (synthetic) | ORG-DEMO-01 |
| Second Demo Manufacturer (synthetic) | ORG-DEMO-02 |
| Demo Woodworks Prishtina (synthetic) | ORG-DEMO-03 (clean dataset for the demo video) |

| User | Organisation | Role |
|---|---|---|
| owner@demo-furniture.example | ORG-DEMO-01 | OWNER |
| editor@demo-furniture.example | ORG-DEMO-01 | EDITOR |
| viewer@demo-furniture.example | ORG-DEMO-01 | VIEWER |
| owner2@demo-furniture.example | ORG-DEMO-02 | OWNER (used to show tenant isolation) |
| demo@demo-furniture.example | ORG-DEMO-03 | OWNER (demo video account) |

One product, `DEMO-CHAIR-001` "Oak dining chair (demo)", is a complete draft that passes readiness.

## Demo-video dataset (ORG-DEMO-03)

`python -m app.scripts.demo_showcase [--base http://localhost:8080/api/v1]` (on the integrated stack: `docker compose exec api python -m app.scripts.demo_showcase --base http://127.0.0.1:8000/api/v1`) signs in as `demo@` and builds the products below **through the HTTP API**, so every passport is anchored by the worker in the Compellio Registry and checked on-chain. It publishes one job at a time, stops at the first job that is not SUCCEEDED (no automatic retry) and skips SKUs that already exist. All names, issuers and PDF documents are synthetic and labelled so; the PDFs state "SYNTHETIC DEMO DOCUMENT".

| SKU | Product | State after the script |
|---|---|---|
| SHOW-TABLE-OAK-01 | Oak dining table (demo) | v1, then an "Inspected" lifecycle event and v2; a synthetic test report and origin declaration |
| SHOW-CHAIR-WAL-01 | Walnut lounge chair (demo), BATCH | v1; a synthetic certificate that expires 30 days after the run |
| SHOW-SHELF-BEE-01 | Beech bookshelf (demo), MODEL | v1 |
| SHOW-BED-PIN-01 | Pine bed frame (demo) | v1, then revoked (v2) |
| SHOW-COFFEE-OAK-01 | Oak coffee table (demo) | complete draft, not published (for a live publication in the video); the script checks it passes readiness. A re-run updates the texts of an unpublished draft |

**Password:** every seed user gets the value of `SEED_DEMO_PASSWORD` from `.env` (at least 12 characters). It is never printed, logged or committed. Choose your own; never reuse a real password. The seed is for local development only and must not run against a shared or production database.

Tests (`backend/tests/db/`) seed the same rows into `trustpass_test` with their own test-only password.
