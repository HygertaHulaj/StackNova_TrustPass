# ADR-005 — Immutable published versions

- **Status:** Proposed
- **Decision:** `passport_versions` rows are insert-only. They store `payload` (JSONB), `canonical_payload` (bytea, the exact bytes sent), `checksum`, `tar_id`, `version_number` and `registry_receipt`. A trigger `BEFORE UPDATE OR DELETE` raises an exception. `passports.current_version` is the only pointer that moves. Drafts live in `products` and related tables and never appear on public endpoints.
- **Reason:** "Every earlier version stays readable" (guide), and the public page must show exactly what was anchored.
- **Trade-offs:** Fixing a published mistake means publishing a new version.
- **Security:** Protects against accidental rewrites. It does not stop a database superuser, which is a documented limitation.
