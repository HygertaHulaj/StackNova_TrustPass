# Publication and public passport API (implemented, Phase 3)

Design: ADR-003 (anchoring), ADR-005 (immutable versions), ADR-006 (serial queue). Contract: `contracts/openapi/openapi.json`.

## Manufacturer endpoints (session required, organisation-scoped: another tenant's resource is 404)

| Method + path | Role | Notes |
|---|---|---|
| `POST /api/v1/products/{id}/publish` `{expectedRevision}` | OWNER, PUBLISHER | Checks revision and readiness, builds and **freezes** the payload (schema v1, JCS bytes, SHA-256), queues a job, returns **202** `PublicationJobOut`. Errors: 422 `not_ready` (+ `issues`), 422 `schema_invalid`, 409 `publication_in_progress` (+ `jobId`), 409 `no_changes`, 409 `revision_conflict`, 409 `product_archived` |
| `GET /api/v1/products/{id}/publication` | any member | `{draftRevision, hasUnpublishedChanges, passport{publicId, status, currentVersion, tarId, publicUrl} \| null, activeJob, lastJob, versions[]}` |
| `GET /api/v1/publication-jobs/{jobId}` | any member | Job status: QUEUED → PROCESSING → SUCCEEDED / FAILED / UNKNOWN, with `errorCode` |
| `POST /api/v1/publication-jobs/{jobId}/reconcile` | OWNER, PUBLISHER | Only for UNKNOWN. Searches `/TAR/find` for the job's `publicationId` and the chain for its checksum. Found on chain → SUCCEEDED; in Registry but not on chain → FAILED `REGISTRY_ONCHAIN_DIVERGENCE`; not in Registry → FAILED `NOT_IN_REGISTRY`. Never re-sends. 503 `reconcile_unavailable` leaves it UNKNOWN |
| `GET /api/v1/products/{id}/lifecycle-events` | any member | Draft-side events with `firstPublishedVersion` |
| `POST /api/v1/products/{id}/lifecycle-events` `{expectedRevision, type, occurredAt, descriptionEn?, descriptionSq?}` | write roles | Types MANUFACTURED, INSPECTED, REPAIRED, MAINTAINED, RECYCLED. `occurredAt` needs a time zone and cannot be in the future. `actor` = organisation name (never a person). Bumps `draftRevision` |
| `DELETE /api/v1/products/{id}/lifecycle-events/{eventId}?expectedRevision=n` | write roles | Only never-published events (409 `event_published`) |

| `POST /api/v1/products/{id}/revoke` `{reason}` | OWNER, PUBLISHER | 202 + job. Queues version n+1 = the **last published** document with `status: "REVOKED"` (unpublished draft changes are NOT included), anchored with `PUT /TAR` like any update. `reason` (3–500 chars) goes to the audit log only. Afterwards the passport is REVOKED: `publish` and `revoke` return 409 `passport_revoked`. Earlier versions stay readable and VERIFIED. 409 `not_published` before the first version |

### Evidence documents (P1-01)

| Method + path | Roles | Notes |
|---|---|---|
| `GET /api/v1/products/{id}/evidence` | any member | `[{id, documentType, title, issuer, certificateNumber?, issueDate?, expiryDate?, visibility, fileName, contentType, sizeBytes, sha256, reviewStatus: "SELF_DECLARED", firstPublishedVersion, createdAt}]` |
| `POST /api/v1/products/{id}/evidence` `{expectedRevision, documentType, title, issuer, certificateNumber?, issueDate?, expiryDate?, visibility, fileName, contentBase64}` | write roles | File: PDF, PNG or JPEG, **detected from the bytes** (magic numbers), max 4 MiB (413 `evidence_too_large`, 422 `evidence_unsupported_type`). Same file twice → 409 `evidence_duplicate`. Bumps `draftRevision`. nginx allows 6 MB on this path only |
| `GET /api/v1/products/{id}/evidence/{evidenceId}/file` | any member | `Content-Disposition: attachment`, `nosniff`, sandbox CSP |
| `DELETE /api/v1/products/{id}/evidence/{evidenceId}?expectedRevision=n` | write roles | Only never-published documents (409 `evidence_published`) |

On publish, **PUBLIC** documents become `complianceEvidence[]` items `{documentType, title, issuer, certificateNumber?, issueDate?, expiryDate?, sha256, reviewStatus: "SELF_DECLARED"}` (schema v1; the file is never anchored, only its SHA-256). PRIVATE documents never enter the payload. Files are stored in PostgreSQL (`evidence_documents.content`, migration 0003).

Deviation from ARCHITECTURE.md's sketch: publishing is addressed by **product** (`/products/{id}/publish`), because the passport row is created by the first publish request.

## Job outcome rules (worker)

| Situation | Status | errorCode |
|---|---|---|
| Chain unreachable / wrong chain before anything was sent | FAILED | `CHAIN_UNAVAILABLE`, `WRONG_NETWORK` |
| Registry connection refused | FAILED | `REGISTRY_UNAVAILABLE` |
| Registry 4xx / TAR not found | FAILED | `REGISTRY_REJECTED`, `TAR_NOT_FOUND` |
| 201 but checksum or on-chain count/checksum disagree (KI-02) | FAILED | `REGISTRY_ONCHAIN_DIVERGENCE` |
| Timeout, connection reset, 5xx after sending, chain unreadable after the write | **UNKNOWN** | `AMBIGUOUS_WRITE` |
| Worker stopped while PROCESSING | **UNKNOWN** | `WORKER_INTERRUPTED` |
| Anything unexpected after sending | **UNKNOWN** | `UNEXPECTED_ERROR` |

UNKNOWN jobs block further publishing of that passport until reconciled; nothing is retried automatically. The previous version always stays current.

## Public endpoints (no login; only published, anchored versions)

| Method + path | Notes |
|---|---|
| `GET /api/v1/public/passports/{publicId}?version=n` | `{publicId, status, currentVersion, passportVersion, isCurrent, publishedAt, anchor{tarId, chainId, contractAddress, registryVersion, onchainIndex, checksum}, payload, versions[]}`. `payload` is parsed from the stored canonical bytes, i.e. exactly what was anchored |
| `GET /api/v1/public/passports/{publicId}/verify?version=n` | Recomputes SHA-256(JCS(document)), reads `getChecksum(onchainIndex)` over RPC (chain ID and contract code checked first). Status VERIFIED / MISMATCH / UNAVAILABLE / NOT_REGISTERED / INVALID_PROOF. `registryCopy`: the Registry's raw copy re-hashed (MATCH / MISMATCH / UNAVAILABLE) |
| `POST /api/v1/public/passports/{publicId}/verify-payload` `{version, payload}` | Tamper demo: verifies a **caller-supplied** document against the anchored version and lists `changedFields`. Stateless, stores nothing, max 64 kB |
| `GET /api/v1/public/passports/{publicId}/evidence/{sha256}` | The document file, only if a **published** version of this passport lists that SHA-256 and the document is PUBLIC; otherwise 404. The public page also hashes a user-chosen file in the browser and compares it with the anchored hash |
| `GET /api/v1/public/passports/{publicId}/qr.svg` / `qr.png` | QR encoding `PUBLIC_APP_URL/p/{publicId}` (never a version or token) |

Never-published passports and unknown IDs return 404.

## Workspace views (sidebar, read-only, organisation-scoped)

| Method + path | Roles | Notes |
|---|---|---|
| `GET /api/v1/passports?status=ACTIVE\|REVOKED` | any member | Published passports only: `{publicId, status, currentVersion, productId, sku, productName, firstPublishedAt, lastPublishedAt, tarId, publicUrl, evidenceCount}` (evidenceCount = published documents) |
| `GET /api/v1/evidence` | any member | All evidence documents of the organisation (no file content), soonest expiry first |
| `GET /api/v1/audit-log?page&pageSize` | OWNER | Audit entries newest first with actor name/email. There is no write API for the log |
| `GET /api/v1/organization` | any member | Organisation profile + members (name, email, role, status, joinedAt) |
