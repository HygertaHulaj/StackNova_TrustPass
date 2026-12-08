# Passport Schema v1

**Status:** draft for T-S02. It needs both developers' review, and freezes with the OpenAPI contract on Wed 9 Dec 18:00.
Files: [`contracts/schemas/passport-v1.schema.json`](../../contracts/schemas/passport-v1.schema.json), [`furniture-v1.schema.json`](../../contracts/schemas/furniture-v1.schema.json), and the examples [`passport-item.json`](../../contracts/examples/passport-item.json), [`passport-batch.json`](../../contracts/examples/passport-batch.json), [`passport-model.json`](../../contracts/examples/passport-model.json). The test `backend/tests/unit/test_passport_schema.py` validates every example (PASS, 2026-12-08).

> This is **our application schema**. It is not an official Compellio, EU, ESPR or UNTP schema. The Registry accepts any JSON (guide G-10).

## What gets hashed

The payload registered as a TAR is exactly this JSON document, serialised with **RFC 8785 JCS**. We send those bytes, and the TAR checksum is `SHA-256(JCS(payload))`, verified in Phase 1. The database stores the same canonical bytes for each version (ADR-005).

## Serialisation rules

| Topic | Rule |
|---|---|
| Object key order | Irrelevant: JCS sorts keys (verified, CP-12). |
| Array order | **Significant.** `composition` keeps the manufacturer's order. `lifecycleEvents` is sorted by `occurredAt`, then `eventId`. `complianceEvidence` is sorted by `issueDate`, then `sha256`. The backend builder sorts; it never relies on DB order. |
| Optional values | **Omitted**, never `null`. `null` is not allowed anywhere. |
| Numbers | Integers only: grams, basis points (10000 = 100 %), months, millimetres. No floats (tested). |
| Unicode | Raw UTF-8 (JCS). Albanian ë and ç verified on-chain (CP-03, CP-12b). Text is stored after NFC normalisation, applied by the backend on input. |
| Timestamps | UTC, second precision, `Z` suffix (`2026-12-10T09:30:00Z`). Dates are `YYYY-MM-DD`. |
| Languages | `localizedText` = `{en?, sq?}` with at least one present. Both are in **one** payload, so switching language never changes the passport identity or the checksum. |
| Unstable metadata | No request IDs or user IDs. `publishedAt` and `publicationId` are fixed when the payload is frozen and never recomputed. |
| Private data | Not allowed by the schema (`additionalProperties: false` everywhere). There are no costs, suppliers, user emails or private evidence. |

## Validation not expressible in JSON Schema (enforced in code)

- The sum of `composition[].percentageBasisPoints` is **exactly 10000**. Drafts may be incomplete; publication requires 10000.
- `recycledContentBasisPoints` ≤ 10000, and it is omitted when unknown. We never invent a value.
- `expiryDate` ≥ `issueDate`. `manufacturedOn` is not in the future.
- `product.categoryAttributes` validates against `furniture-v1` when `category = furniture`.
- `passportVersion` is the previous value + 1. `previousChecksum` is the SHA-256 of the previous version's canonical bytes. This hash-chains the versions in the payload itself, so a reader can check the history order independently of the Registry.

## Versioning (`schemaVersion`)

- `1.0.0` = this file. Additive optional fields → minor version (`1.1.0`). Removing or renaming a field or tightening a rule → major version, with a new schema file `passport-v2.schema.json`.
- Every published version keeps the `schemaVersion` it was published with. Verification never needs the schema; it hashes the stored JSON.
- The public UI renders by `schemaVersion`.

## Granularity (ADR-004)

`MODEL`: one passport for a product model, with no serial or batch number. `BATCH`: `product.batchNumber` is required (enforced in code). `ITEM`: `product.serialNumber` is required (enforced in code). The demo uses ITEM.

## TAR profile (`@context`, P1)

`@context` is optional. When the DPP profile TAR exists for the environment (Phase 1 proved a profile reference works, CP-14), the builder sets `@context` to that environment's profile TAR ID, read from configuration and never hardcoded (ADR-010).
