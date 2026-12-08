# Product API (implemented, Phase 2)

All endpoints need a session. Every query is scoped to the caller's organisation: **a product from another organisation returns 404**, exactly like a missing one. JSON is camelCase.

| Method + path | Role | Notes |
|---|---|---|
| `GET /api/v1/products?page&pageSize&q&status` | any member | `{items, total, page, pageSize}`; `q` searches SKU, model name and product names (wildcards escaped); `status` = DRAFT or ARCHIVED |
| `POST /api/v1/products` | write | Creates a DRAFT, revision 1. Body: product fields + `materials[]` + `translations{en?, sq?}`. 409 `duplicate_sku` |
| `GET /api/v1/products/{id}` | any member | Full draft incl. `compositionTotalBasisPoints` |
| `PATCH /api/v1/products/{id}` | write | Requires `expectedRevision`. Only fields present change; `null` clears an optional field (`sku`, `granularity` cannot be null). 409 `revision_conflict` (+ `currentRevision`), 409 `product_archived` |
| `PUT /api/v1/products/{id}/materials` | write | `{expectedRevision, materials[]}` replaces the whole composition (order = position) |
| `PUT /api/v1/products/{id}/translations/{en\|sq}` | write | `{expectedRevision, productName?, description?, careInstructions?, repairInstructions?, recyclingInstructions?}` |
| `DELETE /api/v1/products/{id}` | write | **Archives** (status ARCHIVED, read-only). Never hard-deletes |
| `GET /api/v1/products/{id}/readiness` | any member | `{ready, issues[{field, code, message}]}` |
| `GET /api/v1/dashboard/summary` | any member | `{totalProducts, draftProducts, archivedProducts, draftsReadyToPublish}` |

## Validation on save (422)
Country codes `^[A-Z]{2}$`; GTIN 8/12/13/14 digits; SKU `^[A-Za-z0-9][A-Za-z0-9._\-/]*$` (≤ 64); weight 1 g–10 t; warranty and spare parts 0–600 months; manufacturing date not in the future; material share 1–10000 basis points (10000 = 100 %); **sum of shares ≤ 10000**; ≤ 30 materials. Text is NFC-normalised and trimmed; empty text becomes null.

## Readiness (required before publishing in Phase 3)
`NAME_MISSING` (name in sq or en), `ORIGIN_MISSING`, `FACILITY_MISSING` (name, city, country), `WEIGHT_MISSING`, `WARRANTY_MISSING`, `SERIAL_REQUIRED` (ITEM), `BATCH_REQUIRED` (BATCH), `DATE_IN_FUTURE`, `COMPOSITION_EMPTY`, `COMPOSITION_NOT_100` (must equal exactly 10000), `REPAIR_MISSING`, `RECYCLING_MISSING`, `ATTRIBUTES_INVALID` (against `contracts/schemas/furniture-v1.schema.json`), `ARCHIVED`.

## Audit
`product.create`, `product.update` (changed field names + new revision), `product.materials`, `product.translation`, `product.archive`.
