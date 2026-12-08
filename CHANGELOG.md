# Changelog

All notable changes are recorded here, following Keep a Changelog.

## [Unreleased]
### Added
- T-B05: Playwright E2E suite against the real stack (journey, access, accessibility, mobile), publication badge in the editor, explicit Albanian date formatting, UI audit.
- Phase 4: integrated deployment `compose.yaml` (postgres, anvil, dcap-web, migrate, api, worker, nginx + Vue build; only nginx published), backend and frontend Dockerfiles, nginx SPA/proxy config, `COOKIE_SECURE` setting, acceptance script, deployment guide.
- Phase 3: passports, immutable versions (DB trigger), publication jobs and single worker with verify-after-write, FAILED/UNKNOWN handling and reconciliation; lifecycle events; public passport, verify, tamper-demo and QR endpoints; publish panel, public passport page with blockchain verification and tamper demo (sq/en).
- Phase 2: PostgreSQL schema + Alembic migration, synthetic seed, cookie-session auth (Argon2id, throttle, origin guard, roles, tenant isolation), product draft API (materials, translations, readiness, optimistic locking, archive, dashboard), OpenAPI update; frontend login, dashboard, product catalogue and 4-step product wizard (sq/en).
- Phase 1: Compellio proof script and smoke-test results; `integrations/compellio` adapter (registry client, chain reader, RFC 8785, anchored write protocol, verification); passport JSON Schema v1 + furniture extension + examples; FastAPI foundation (problem+json, request ID, health); `compose.dev.yaml` with digest-pinned images; Vue 3 frontend foundation (i18n sq/en, layouts, design tokens, API client, tests).
- Phase 0 documentation: requirements, Compellio research, architecture, MVP scope, ADR-001…010, collaboration workflow.
### Fixed
- Lifecycle events now show their published version right after publishing; layout overflow at 768 px and in Albanian at 320 px; touch targets < 24 px; contrast of success text and input borders; nested live regions; reduced motion; Albanian terminology (36 strings).
