# API Collaboration

1. A defines or changes the endpoints in FastAPI (Pydantic models with examples).
2. A exports `contracts/openapi/openapi.json` and commits it in the same PR.
3. B runs `npm run gen:api` (openapi-typescript) and updates the consumers.
4. Breaking changes (removing or renaming a field, changing a status code) after the Wed 9 Dec 18:00 freeze need both developers' agreement and a note in the PR.
5. Until the real endpoints exist, B builds against `contracts/examples/*.json` behind a clearly named dev-only mock (`src/services/mocks/`). The mock is **never used on the demo path**; T-B04 removes it.

Conventions: `/api/v1` prefix; JSON in camelCase; RFC 9457 problem+json errors `{type,title,status,detail,instance,errors?}`; pagination `?page=&pageSize=` returning `{items,total,page,pageSize}`; UTC ISO-8601 timestamps; `X-Request-ID` echoed in responses.
