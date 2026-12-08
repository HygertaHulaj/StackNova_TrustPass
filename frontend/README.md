# TrustPass frontend (Vue 3 + TypeScript + Vite)

Owner: Developer B. Conventions: [docs/frontend/DESIGN_SYSTEM.md](../docs/frontend/DESIGN_SYSTEM.md).

```bash
npm ci
npm run gen:api     # regenerate src/types/api.d.ts from contracts/openapi/openapi.json
npm run dev         # http://localhost:5173 (proxies /api to http://localhost:8000)
npm run typecheck && npm test && npm run build
```
