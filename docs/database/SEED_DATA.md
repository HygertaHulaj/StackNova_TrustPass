# Seed data (synthetic, development only)

`cd backend && .venv/Scripts/python -m app.scripts.seed` creates the rows below if they are missing (idempotent: a second run creates nothing).
All names are **synthetic**. `demo-furniture.example` is an RFC 2606 reserved domain that cannot receive email. No real manufacturer or person is represented.

| Organisation | Identifier |
|---|---|
| Demo Furniture Workshop (synthetic) | ORG-DEMO-01 |
| Second Demo Manufacturer (synthetic) | ORG-DEMO-02 |

| User | Organisation | Role |
|---|---|---|
| owner@demo-furniture.example | ORG-DEMO-01 | OWNER |
| editor@demo-furniture.example | ORG-DEMO-01 | EDITOR |
| viewer@demo-furniture.example | ORG-DEMO-01 | VIEWER |
| owner2@demo-furniture.example | ORG-DEMO-02 | OWNER (used to show tenant isolation) |

One product, `DEMO-CHAIR-001` "Oak dining chair (demo)", is a complete draft that passes readiness.

**Password:** every seed user gets the value of `SEED_DEMO_PASSWORD` from `.env` (at least 12 characters). It is never printed, logged or committed. Choose your own; never reuse a real password. The seed is for local development only and must not run against a shared or production database.

Tests (`backend/tests/db/`) seed the same rows into `trustpass_test` with their own test-only password.
