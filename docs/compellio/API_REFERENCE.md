# Compellio Registry API — Reference (DCAP.Web @ `341ddd7`)

> Derived from the controller source code and **checked by experiment on 2026-12-08** against `dcap-web v0.0.9` (✅ = called successfully; see docs/testing/COMPELLIO_SMOKE_TEST.md and `contracts/examples/compellio/`).

Base URL: on the host `http://localhost:6060` (upstream compose); between containers `http://registry-api:8080`. There is no authentication.

| Method | Path | Body | Success | Errors | Used by TrustPass | Verified |
|---|---|---|---|---|---|---|
| POST | `/api/v1/TAR` | any JSON | **201** `TAR` | 400 (not JSON), 500 (deploy failure, expected) | Create passport, create profile | ✅ |
| GET | `/api/v1/TAR/{tarId}` | — | 200 `TAR` (latest version) | 404 | Read the current version | ✅ |
| PUT | `/api/v1/TAR/{tarId}` | any JSON | **201** `TAR` (new version) | 400, 404 | New passport version | ✅ |
| GET | `/api/v1/TAR/version/{tarId}:{n}` | — | 200 `TAR` | 400 `"NoSemicolonInId"` / `"VersionIsNotANumber"`, 404 | Historical version | ✅ |
| GET | `/api/v1/TAR/version/raw/{tarId}:{n}` | — | 200 string (raw stored JSON) | 400, 404 | Byte-level check of the stored payload | ✅ |
| GET | `/api/v1/TAR/version/canonicalized/{tarId}:{n}` | — | 200 string, **the same as raw (no canonicalisation)** | 400, 404 | Not used | ☐ |
| POST | `/api/v1/TAR/find` | `{"k":"substring", …}` | 200 `TAR[]` (raw JSON contains **any** of the values) | 404 when there are no matches | Reconciliation after an ambiguous write | ✅ |
| GET | `/api/v1/TAR/tarId/{receipt-uuid}` | — | 200 `TAR` | 404 | Not used | ☐ |
| GET | `/api/v1/TAR/receipt/{receipt-uuid}` (+ `/raw/`, `/canonicalized/`) | — | 200 | 404 | Reconciliation | ☐ |
| POST | `/api/v1/TAR/sd/{tarId}`, `/api/v1/TAR/receipt/sd/{uuid}` | dict | 200 (ignores the body) | 404 | Not used | ☐ |
| DELETE | `/api/v1/TAR/{tarId}` | — | 204, **no-op** | 404 | **Never used** | ☐ |
| GET | `/swagger` | — | Swagger UI (only when `ASPNETCORE_ENVIRONMENT=Development`) | — | Docs | ✅ |

## `TAR` response model (from `TAR.cs` and the README examples)

```json
{
  "id": "urn:tar:eip155.31337:<contract-address>",
  "receipt": "<uuid v4, one per version>",
  "data": { "...": "the JSON exactly as submitted (re-serialised)" },
  "checksum": "0x<64 UPPERCASE hex>",
  "version": 1,
  "_sdHashes": null
}
```

## Notes

- `tarId` contains `:`. Both a raw `:` and `%3A` work (verified). Format: `urn:tar:eip155.31337:0x<lowercase address>`.
- Timing: POST about 4.5 s; PUT about 0.1 s (Anvil). **PUT returns 201 even when the chain is down (KI-02).** POST returns 500 with a plain-text stack trace when the chain is down.
- `/find` returns one entry per version; deduplicate by `id`.
- In the version endpoints, the version is taken from the **last** `:` segment.
- There is no pagination, listing or authentication.
- Write one TAR at a time (guide G-12).
