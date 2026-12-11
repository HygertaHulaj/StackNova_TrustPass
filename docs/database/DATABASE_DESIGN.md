# Database design (Phase 2)

**State:** implemented and migrated: `0001_phase_2_core_tables` and `0002_phase_3_passports_and_publication`. PostgreSQL 17, SQLAlchemy 2 models in `backend/app/database/models.py`.

## ER diagram

```mermaid
erDiagram
    users ||--o{ memberships : has
    organizations ||--o{ memberships : has
    organizations ||--o{ products : owns
    users |o--o{ products : created_by
    products ||--o{ product_materials : "composition (ordered)"
    products ||--o{ product_translations : "texts (en, sq)"
    organizations |o--o{ audit_logs : scope
    users |o--o{ audit_logs : actor
    products ||--o{ lifecycle_events : history
    products ||--o| passports : "published as"
    passports ||--o{ publication_jobs : attempts
    passports ||--o{ passport_versions : "immutable versions"
    publication_jobs ||--o| passport_versions : produced
```

## Tables

| Table | Purpose | Key columns |
|---|---|---|
| `users` | People who sign in | `email` (unique, must be lowercase), `password_hash` (Argon2id), `full_name`, `is_active`, `is_platform_admin` |
| `organizations` | Manufacturer tenants | `public_identifier` (unique, e.g. `ORG-DEMO-01`), `name`, `country_code` (`^[A-Z]{2}$`), `organization_type` (`MANUFACTURER`), `verification_status` (`UNVERIFIED`/`VERIFIED`), `is_active` |
| `memberships` | User ↔ organisation with a role | unique (`user_id`, `organization_id`); `role` ∈ OWNER, EDITOR, PUBLISHER, VIEWER; `status` ∈ ACTIVE, DISABLED |
| `products` | Editable product draft (the source for future passports) | `organization_id`, `sku` (unique per organisation), `gtin`, `model_name`, `category_code` (`furniture`), `schema_version` (`1.0.0`), `granularity` (ITEM/BATCH/MODEL), `batch_number`, `serial_number`, `origin_country`, `manufactured_on`, facility (`facility_name/city/country`, embedded, no facilities table), `weight_grams`, `warranty_months`, `spare_parts_months`, `attributes` (JSONB, furniture-v1 schema), `draft_revision`, `status` (DRAFT/ARCHIVED) |
| `product_materials` | Composition rows | `product_id` (cascade delete), `position` (unique per product), `material_name`, `material_code`, `percentage_basis_points` (1–10000), `recycled_basis_points` (0–10000 or null), `origin_country` |
| `product_translations` | Language texts | PK (`product_id`, `language`); `language` ∈ en, sq; `product_name`, `description`, `care/repair/recycling_instructions` |
| `audit_logs` | Append-only record of security-relevant actions | `actor_user_id`, `organization_id`, `action` (e.g. `auth.login`, `product.update`), `resource_type`, `resource_id`, `metadata` JSONB (secret-looking keys dropped), `request_id`, `created_at` |

| `lifecycle_events` | Draft-side events (MANUFACTURED, INSPECTED, REPAIRED, MAINTAINED, RECYCLED) | `product_id`, `event_type`, `occurred_at`, `actor` (organisation name), `description_en/sq`, `first_published_version` (set when first anchored; then undeletable) |
| `passports` | One per product (ADR-004) | `public_id` (`TP-` + 10 Crockford base32, unique), `tar_id` (unique, set by the first successful publish), `current_version`, `status` ACTIVE/REVOKED |
| `publication_jobs` | One publish attempt; its id is the payload's `publicationId` | `kind` CREATE/UPDATE, `status` QUEUED/PROCESSING/SUCCEEDED/FAILED/UNKNOWN, `passport_version`, `draft_revision`, frozen `payload` + `canonical_payload` (bytea) + `checksum`, `error_code`, `error_detail`, timestamps |
| `passport_versions` | **Insert-only** published versions (ADR-005) | `passport_version`, `payload`, `canonical_payload` (the exact anchored bytes), `checksum`, `tar_id`, `chain_id`, `contract_address`, `registry_version`, `onchain_index` (stored, never derived: KI-07), `registry_receipt`, `publication_job_id` (unique), `draft_revision`, `published_at` |

All primary keys are UUIDs except `audit_logs.id` (integer) and `product_translations` (composite). Timestamps are `timestamptz`.

## Constraints (enforced by the database)

| Constraint | Rule |
|---|---|
| `ck_users_email_lowercase` | `email = lower(email)` |
| `ck_organizations_country_code` | two upper-case letters |
| `ck_memberships_role`, `ck_memberships_status` | closed value sets above |
| `uq_products_organization_id_sku` | SKU unique **within** an organisation (two tenants may reuse a SKU) |
| products checks | `gtin` 8/12/13/14 digits; `weight_grams > 0`; `warranty_months` 0–600; `spare_parts_months` 0–600; `draft_revision ≥ 1`; granularity and status value sets |
| `uq_product_materials_position` | one row per (product, position) |
| material checks | `percentage_basis_points` 1–10000; `recycled_basis_points` 0–10000 or null |
| `uq_publication_jobs_one_active` | partial unique index: at most one QUEUED/PROCESSING/UNKNOWN job per passport |
| `uq_passport_versions_number` | one row per (passport, version) |
| `trg_passport_versions_immutable` | `BEFORE UPDATE OR DELETE` raises "insert-only (ADR-005)". A superuser can still disable it (documented limitation) |
| passports / versions checks | `public_id` format; `checksum` 64 lowercase hex; `onchain_index ≥ 0` |

Rules that span rows (composition must total exactly 10000 basis points, serial number for ITEM, etc.) are **readiness rules** checked in code (`GET /products/{id}/readiness`), because drafts may be incomplete. The API rejects a composition **over** 100 % on save.

## Indexes

| Index | Why |
|---|---|
| `ix_products_organization_id_status_updated_at` | Catalogue list: tenant + status filter, newest first |
| unique indexes above | Lookups by email, organisation identifier, (org, sku), (product, position) |
| `ix_audit_logs_organization_id_created_at` | Per-tenant audit browsing |
| `ix_publication_jobs_status_created` | Worker claims the oldest QUEUED job (`FOR UPDATE SKIP LOCKED`) |
| `ix_lifecycle_events_product_occurred` | Events per product in time order |

## Concurrency

Every draft change increments `products.draft_revision`. Writers must send `expectedRevision`; a mismatch returns **409 `revision_conflict`** with `currentRevision`. Rows are locked with `SELECT … FOR UPDATE` during a change.

## Migrations

See [MIGRATION_POLICY.md](MIGRATION_POLICY.md). Verified on 2026-12-08 for 0001 and again for 0002: `upgrade head` on the dev DB; `upgrade → downgrade base → upgrade` on `trustpass_test`; `alembic check` reports no drift.
