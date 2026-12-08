# Changelog

All notable changes are recorded here, following Keep a Changelog.

## [Unreleased]
### Added
- Phase 3: passports, immutable versions (DB trigger), publication jobs and single worker with verify-after-write, FAILED/UNKNOWN handling and reconciliation; lifecycle events; public passport, verify, tamper-demo and QR endpoints; publish panel, public passport page with blockchain verification and tamper demo (sq/en).
- Phase 2: PostgreSQL schema + Alembic migration, synthetic seed, cookie-session auth (Argon2id, throttle, origin guard, roles, tenant isolation), product draft API (materials, translations, readiness, optimistic locking, archive, dashboard), OpenAPI update; frontend login, dashboard, product catalogue and 4-step product wizard (sq/en).
- Phase 1: Compellio proof script and smoke-test results; `integrations/compellio` adapter (registry client, chain reader, RFC 8785, anchored write protocol, verification); passport JSON Schema v1 + furniture extension + examples; FastAPI foundation (problem+json, request ID, health); `compose.dev.yaml` with digest-pinned images; Vue 3 frontend foundation (i18n sq/en, layouts, design tokens, API client, tests).
- Phase 0 documentation: requirements, Compellio research, architecture, MVP scope, ADR-001…010, collaboration workflow.
