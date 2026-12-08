# Technology Stack

**Phase 1 update (2026-12-08): the versions below are installed and tested.** Backend pins are in `backend/pyproject.toml`. Frontend exact versions are in `frontend/package-lock.json`. Images are pinned by digest in `compose.dev.yaml`.

## Backend (Python 3.12)

| Package | Latest seen | Purpose | Notes |
|---|---|---|---|
| fastapi | 0.165.2 | HTTP API, OpenAPI | requires Python ≥3.11 |
| uvicorn | 0.56.0 | ASGI server | |
| pydantic / pydantic-settings | 2.14.4 / 2.16.4 | validation, config | |
| sqlalchemy | 2.1.10 | ORM | |
| alembic | 1.20.1 | migrations | |
| psycopg[binary] | 3.3.9 | PostgreSQL driver | |
| httpx | 0.29.0 | Registry client | |
| web3 | 8.0.0 | read-only contract calls | Works with the DCAPv2 ABI (CP-08, integration tests). |
| rfc8785 | 0.1.4 | RFC 8785 JCS (Trail of Bits) | Number and escape vectors unit-tested; output matched on-chain checksums. |
| argon2-cffi | 25.1.0 | Argon2id password hashing | |
| pyjwt | 2.15.1 | session JWT | |
| segno | 1.6.6 | QR PNG/SVG | No Pillow needed for SVG. Chosen over `qrcode`. |
| jsonschema | 4.26.0 | passport schema validation | |
| pytest / ruff / mypy | 9.2.0 / 0.17.6 / 2.4.1 | test, lint+format, types | |

## Frontend (Node 26 locally; container uses Node LTS)

| Package | Latest seen | Notes |
|---|---|---|
| vue | 3.5.47 | |
| vite | 8.4.2 | |
| typescript | **6.0.3** (installed) | The Vite `vue-ts` template pins `~6.0.3`, so TS 7 is not used. vue-tsc 3.4.1. |
| vue-router | 5.6.1 | |
| tailwindcss | 4.3.5 | |
| shadcn-vue / reka-ui | 2.9.0 / 2.12.0 | **Not installed.** Developer B decides. |
| vue-tsc / jsdom / @vue/test-utils | 3.4.1 / 31.0.1 / 2.6.0 | installed |
| @tanstack/vue-query | 5.108.7 | server state |
| pinia | 4.1.0 | auth state only |
| vue-i18n | 11.4.27 | sq, en |
| lucide-vue-next | 1.0.0 | icons |
| openapi-typescript | 7.13.0 | **Run with `npx`, not installed:** its peer dependency is `typescript@^5` and conflicts with TS 6 (ERESOLVE). `npm run gen:api` uses `npx -y openapi-typescript@7.13.0`. |
| vitest / @playwright/test | 5.1.2 / 1.65.2 | Playwright **not installed yet** (T-B05) |

## Infrastructure

| Component | Image | Reason |
|---|---|---|
| Compellio Registry | `ghcr.io/compellio/dcap-web:v0.0.9@sha256:669f9fee…b2fc` (same digest as `latest`) | Required by the challenge |
| Chain | `ghcr.io/foundry-rs/foundry:stable@sha256:04375265…df46` (anvil, cast 1.5.1) | Upstream default |
| PostgreSQL | `postgres:17.12-alpine@sha256:cc4e2396…04c0` | ADR-002 |
| Web | `nginx:alpine` (pin) | serves the SPA and proxies `/api` |
| Explorer | `otterscan/otterscan` | optional, development only |

**Not used** (and why): Redis, RabbitMQ, Kafka and Kubernetes. A single PostgreSQL job table with one worker is enough at PoC scale, and the Registry cannot handle parallel writes anyway.

## Licensing notes

The Compellio components are GPL-3.0 and are used as separate services over HTTP and RPC. Our own licence is a **team decision (open)**. MIT or Apache-2.0 are typical choices; GPL-3.0 is also possible to match upstream.

Note: npm 11 did not run the `vue-demi` postinstall script (pulled in by @tanstack/vue-query) because it is not on the allow-list. The build and tests pass without it.
