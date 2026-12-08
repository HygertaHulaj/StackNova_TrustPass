# ADR-009 — OpenAPI as the frontend/backend contract

- **Status:** Proposed
- **Decision:** FastAPI generates the OpenAPI document, which is exported to `contracts/openapi/openapi.json` by `python -m app.scripts.export_openapi` and committed. The frontend generates `src/types/api.d.ts` with `openapi-typescript`. Contract changes go through a PR reviewed by both developers. A CI check (P1) fails if the export differs from the committed file. Errors use RFC 9457 `application/problem+json`. All routes live under `/api/v1`.
- **Consequences:** Contract v1 is frozen Wed 9 Dec 18:00. After that, changes are additive only unless both developers agree.
