# Architecture (proposal, Phase 0)

**Status:** proposed. Nothing is implemented yet. The design is a **modular monolith** (ADR-001): one FastAPI codebase that runs as two processes (API and publication worker), one PostgreSQL database, and the upstream Compellio Registry with Anvil.

## System context

```mermaid
flowchart LR
  M[Manufacturer staff] -->|browser| TP[TrustPass]
  C[Buyer / regulator / recycler] -->|scan QR, phone| TP
  TP -->|REST: register/update TAR| REG[Compellio Registry API]
  REG -->|deploy contract / push checksum| BC[(EVM chain: Anvil 31337)]
  TP -->|JSON-RPC eth_call: independent read| BC
```

## Containers

```mermaid
flowchart TB
  subgraph public network
    NGINX[nginx: SPA + /api proxy]
  end
  subgraph internal network
    API[backend API: FastAPI/uvicorn]
    WRK[publication worker: same image]
    PG[(PostgreSQL 17)]
    FS[(evidence volume, P1)]
    REG[registry-api: dcap-web]
    ANV[ethereum: anvil]
  end
  NGINX --> API
  API --> PG
  WRK --> PG
  WRK -->|POST/PUT /api/v1/TAR| REG
  WRK -->|eth_call getChecksum| ANV
  API -->|eth_call verify| ANV
  REG --> ANV
  API --> FS
```

In development (`compose.dev.yaml`), the infrastructure runs in Docker and the API and Vite dev server run on the host. The Registry (6060) and Anvil (8545) are published to localhost **only for development**. The integrated `compose.yaml` publishes Nginx only.

## Backend components

```text
backend/app/
  core/          config (pydantic-settings), security (argon2, jwt), errors (RFC 9457), logging, request-id
  database/      engine, session, base
  modules/
    auth/        login, logout, me
    organizations/  membership lookup, role checks (tenant guard dependency)
    products/    drafts, materials, translations, readiness validation
    passports/   payload builder, publish, versions, public read, QR
    lifecycle/   events (included in the next published version)
    verification/  verify service (calls integrations.compellio.blockchain)
    audit/       append-only audit log
  integrations/compellio/
    registry.py  HTTPX client for /api/v1/TAR (timeouts, response models)
    blockchain.py  web3.py read-only client, DCAPv2 ABI, getChecksum/totalVersions
    canonicalize.py  RFC 8785 (library `rfc8785`) + sha256
    tar_id.py    parse/format urn:tar:eip155.<chain>:<addr>
  workers/publication.py  claim job (FOR UPDATE SKIP LOCKED) + pg_advisory_lock → registry → verify → persist
```

## Publication sequence (ADR-003, ADR-006)

```mermaid
sequenceDiagram
  participant UI
  participant API
  participant DB as PostgreSQL
  participant W as Worker
  participant R as Registry
  participant C as Chain
  UI->>API: POST /products/{id}/publish (expected draft_revision) [implemented path; passport created on first publish]
  API->>API: authz (PUBLISHER), readiness, build payload
  API->>API: canonical = JCS(payload); checksum = sha256(canonical)
  API->>DB: insert publication_job(QUEUED, canonical, checksum) [unique active job per passport]
  API-->>UI: 202 {jobId}
  W->>DB: claim job → PROCESSING (short tx)
  W->>R: POST /TAR (v1) or PUT /TAR/{id} (vN), body = canonical bytes
  alt timeout / 5xx / connection reset after send
    W->>DB: job UNKNOWN (no auto-retry) → reconcile via /TAR/find nonce
  end
  R->>C: deploy DCAPv2 / push(checksum)
  R-->>W: 201 {id, version, checksum}
  W->>W: assert response.checksum == our checksum (case-insensitive)
  W->>C: totalVersions() ≥ version; getChecksum(version-1)
  alt equal
    W->>DB: insert passport_version (immutable), move current pointer, audit, job SUCCEEDED
  else not equal / missing
    W->>DB: job FAILED (or UNKNOWN), previous version untouched
  end
  UI->>API: poll GET /publication-jobs/{id}
```

## Verification sequence

```mermaid
sequenceDiagram
  participant P as Phone
  participant API
  participant DB
  participant C as Chain
  P->>API: GET /public/passports/{publicId}/verify?version=n
  API->>DB: load passport_version n (canonical bytes, tar_id)
  API->>API: local = sha256(JCS(payload))
  API->>C: eth_chainId, eth_getCode, totalVersions, getChecksum(n-1)
  API-->>P: {result: VERIFIED|MISMATCH|UNAVAILABLE|NOT_REGISTERED|INVALID_PROOF, checksums, tarId, chainId, contract, algorithm: "SHA-256", canonicalization: "RFC8785-JCS", checkedAt}
```

Optionally, the verify endpoint can also fetch `GET /TAR/version/{id}:{n}` from the Registry and compare it with our stored copy. That shows that the Registry's off-chain copy also matches.

## Data ownership

| Store | Holds | Notes |
|---|---|---|
| PostgreSQL | users, orgs, memberships, product drafts, materials, translations, lifecycle events, passports, **immutable passport_versions** (payload + canonical bytes + checksum + TAR id), publication_jobs, audit_logs | The source of truth for the application. |
| Registry (`/data`) | Off-chain JSON for each TAR version and the CSV index | Holds public passport data only. |
| Chain (Anvil state) | One DCAPv2 contract per passport; checksum per version | A volume plus graceful stop is needed for persistence. |
| Evidence volume (P1) | Uploaded files under server-generated keys | Only the hashes and metadata of public evidence enter the passport. |

## Trust limitations (summary; detail in `docs/security/INTEGRITY_MODEL.md`, Phase 4–5)

A VERIFIED result proves only that the **displayed data equals what was anchored**. It does not prove that the manufacturer's declarations are true, that the physical item is genuine (a QR code can be copied), that a certificate is authentic, or that the product complies with regulation. A local Anvil chain run by us is not independent. A public or consortium network would be. That is a P2 item.
