# AGENTS.md — TrustPass persistent instructions

## Objective
TrustPass is a Digital Product Passport (DPP) PoC for **BlockJump Innovation Challenge 2**. It targets Kosovo furniture and wood manufacturers. Manufacturers publish passports through the **Compellio Registry API**; buyers scan a QR code, read the passport and verify it independently on-chain.
**Deadline: Sun 13 Dec 2026, 23:59 CET** (internal target 18:00). Judging: 70 % working Registry API use that matches the report, 30 % adoption plan.

## Official sources (read before changing scope)
- Challenge: https://kutia.net/wp-content/uploads/2026/11/BlockJump_Challenge_2_-_Digital_Product_Passports_v1.2.pdf (summary: docs/research/CHALLENGE_REQUIREMENTS.md)
- Guide: https://kutia.net/wp-content/uploads/2026/11/BlockJump_Getting_Started_Guide_Registry_API_BCBCTI_v1.1.pdf (docs/research/OFFICIAL_GUIDE_ANALYSIS.md)
- Registry: https://github.com/compellio/DCAP.Web (docs/research/COMPELLIO_RESEARCH.md)

## Architecture (docs/ARCHITECTURE.md)
Modular monolith. Vue 3 SPA → (nginx) → FastAPI API + publication worker → PostgreSQL. The worker is the **only** Registry writer and runs one write at a time. The Compellio Registry (dcap-web) deploys one DCAPv2 contract per passport on Anvil (chain 31337). The backend reads `getChecksum` over RPC itself.

## Facts you must not get wrong (sources: COMPELLIO_RESEARCH.md; confirm against Phase 1 results)
- Send **RFC 8785 (JCS) canonical bytes** as the Registry request body. The Registry hashes the raw body.
- On-chain versions start at 0, but **never derive the index from the API version**: after a silent chain failure they drift (KI-07). Store `onchain_index` per version from the anchoring protocol (ADR-003) and read `getChecksum(uint256) returns bytes32` (DCAPv2 ABI, **not** the old DCAPToken ABI).
- Verify on-chain after every write. The Registry can return 201 even when the on-chain push failed.
- Never call the Registry in parallel. Never automatically retry an ambiguous write (job status UNKNOWN).
- TAR IDs and contract addresses are per-environment data. Never hardcode them.

## Stack
Backend: Python 3.12, FastAPI, Pydantic 2, SQLAlchemy 2, Alembic, psycopg 3, HTTPX, web3.py, rfc8785, argon2-cffi, PyJWT, segno, pytest, ruff, mypy.
Frontend: Vue 3, TS strict, Vite, Vue Router, Tailwind, TanStack Vue Query, Pinia (auth only), vue-i18n (sq, en), openapi-typescript, Vitest, Playwright.
Infra: Docker Compose, PostgreSQL, dcap-web, Foundry anvil, nginx. Pinned versions: docs/TECHNOLOGY_STACK.md.

## Repository layout
`backend/` (app/core, database, modules/*, integrations/compellio, workers) · `frontend/` · `infrastructure/` · `contracts/` (openapi, schemas, profiles, examples) · `docs/`.

## Ownership
Developer A: backend, DB, infra, Compellio, OpenAPI. Developer B: frontend, UX, i18n, a11y. Shared: schema, contract, E2E, report. See docs/collaboration/.

## Git rules
Branch off `develop` (`feature/*`, `fix/*`, `docs/*`). Use Conventional Commits. Open a PR into `develop`. Never force-push shared branches, rewrite merged migrations, commit `.env` or keys, or modify the other developer's unfinished work. Commit or push only when a human asks.

## Testing
Use pytest (unit tests with a mocked Registry, plus integration tests marked `@pytest.mark.compellio` against a real Registry), Vitest and Playwright. Record actual results in docs/testing/. Statuses: NOT_RUN, PASS, FAIL, BLOCKED, NOT_APPLICABLE. **Never fabricate results.** A blocked test is never a pass.

## Security
Argon2id. HttpOnly SameSite=Strict JWT cookie. Every private query is scoped by organisation, and a resource from another organisation returns 404. Public endpoints return only published snapshots. The Registry and RPC are never exposed publicly. The signing key exists only in the Registry container. No secrets in logs.

## Documentation
Update docs/PROJECT_STATUS.md, docs/TASK_BOARD.md, a per-session handover in docs/handovers/<dev>/, and the relevant technical docs at the end of every task. Docs describe **what exists**. Planned work is labelled as planned.

## Commands
Integrated deployment: `docker compose up -d --build --wait` (compose.yaml, docs/deployment/DEPLOYMENT.md). Development, see README.md "Getting started": compose.dev up, `alembic upgrade head`, `python -m app.scripts.seed`, pytest (needs the `trustpass_test` DB), `pytest -m compellio` (real stack), the worker `python -m app.workers.publication`, `npm run gen:api`, vitest, `npm run e2e` (Playwright against the integrated stack).

## Prohibited
Inventing requirements, endpoints, ABI signatures or test results. Mock blockchain on the demo path. Mainnet. Reusing the public Anvil key on a live network. `docker compose down -v` on a working environment without approval. Claims of EU certification or physical authenticity. Invented partnerships or manufacturer data. BCBCTI, STIX, TAXII, tokens, NFTs, or custom contracts.

## For future AI sessions
Before each task, read this file, docs/PROJECT_STATUS.md, docs/TASK_BOARD.md, docs/HANDOVER.md and the relevant ADRs, and check `git status`. Work one phase at a time and stop at phase gates for human approval. Prefer the smallest change that meets the P0 acceptance criteria. The deadline beats architectural ambition.
