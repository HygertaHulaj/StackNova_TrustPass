# TrustPass: Digital Product Passports you can verify

TrustPass is a proof of concept for **BlockJump Innovation Challenge 2: Digital Product Passports**. It starts with Kosovo furniture and wood manufacturers.

A manufacturer records a product's origin, material composition, warranty, and repair or recycling guidance, plus lifecycle events. TrustPass publishes each passport version as a **Tokenised Asset Record (TAR)** through the **Compellio Registry API**. A buyer, regulator or recycler scans the QR code on the product, reads the passport in Albanian or English, and can check that the data they see matches the SHA-256 checksum anchored on-chain.

> **Status: Phase 1 complete.** The real Compellio integration is proven, and the adapter, schema and foundations exist. **There are no manufacturer or passport screens yet.** See [docs/PROJECT_STATUS.md](docs/PROJECT_STATUS.md).

## Planned features (MVP, see [docs/MVP_SCOPE.md](docs/MVP_SCOPE.md))
- Manufacturer login and product draft wizard: identity, origin, composition, circularity
- Publication through the real Compellio Registry, serialised, with on-chain verification after every write
- New versions on update or lifecycle event; every earlier version stays readable and verifiable
- Public mobile passport `/p/{publicId}` with a stable QR code, Albanian and English
- Independent verification panel and a tamper demonstration

## Architecture

```mermaid
flowchart LR
  UI[Vue SPA] --> API[FastAPI API]
  API --> PG[(PostgreSQL)]
  W[Publication worker] --> PG
  W -->|POST/PUT /api/v1/TAR| REG[Compellio Registry]
  REG --> CH[(Anvil chain 31337)]
  API -->|getChecksum| CH
  W -->|getChecksum| CH
```

Details: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) · Stack: [docs/TECHNOLOGY_STACK.md](docs/TECHNOLOGY_STACK.md)

## Run the whole PoC (integrated deployment)
Prerequisites: Docker Desktop. Copy `.env.example` to `.env` and fill the `DEMO_*` values and `SEED_DEMO_PASSWORD`.

```powershell
docker compose up -d --build --wait                    # postgres, anvil, Registry, migrations, API, worker, nginx
docker compose exec api python -m app.scripts.seed     # synthetic demo users and a draft product
```

Open http://localhost:8080 (phones: `http://<LAN-IP>:8080`, set `DEMO_PUBLIC_APP_URL`). Only port 8080 is published. Stop with `docker compose stop`; never `down -v`. Details: [docs/deployment/DEPLOYMENT.md](docs/deployment/DEPLOYMENT.md).

## Getting started (development)
Prerequisites: Docker Desktop (running), Git, Python 3.12, Node.js 22+.

```bash
cp .env.example .env                                   # local placeholders only
docker compose -f compose.dev.yaml up -d --wait        # Postgres, Anvil, Compellio Registry (127.0.0.1 only)

cd backend
python -m venv .venv && .venv/Scripts/pip install -e ".[dev]"     # Linux/macOS: .venv/bin/...
.venv/Scripts/python -m alembic upgrade head   # create/upgrade tables
.venv/Scripts/python -m app.scripts.seed       # synthetic demo users + product (needs SEED_DEMO_PASSWORD in .env)
docker compose -f ../compose.dev.yaml exec postgres createdb -U trustpass trustpass_test   # once, for DB tests
.venv/Scripts/python -m uvicorn app.main:app --reload --port 8000
.venv/Scripts/python -m app.workers.publication   # exactly ONE worker: the only Registry writer (second one refuses)
.venv/Scripts/python -m pytest                 # unit tests (mocked Registry) + DB tests (trustpass_test)
.venv/Scripts/python -m pytest -m compellio    # REAL Registry + chain integration tests
.venv/Scripts/python -m app.scripts.export_openapi   # refresh contracts/openapi/openapi.json

cd ../frontend
npm ci && npm run gen:api && npm run dev       # http://localhost:5173 (proxies /api → :8000)
npm run typecheck && npm test && npm run build
npm run e2e                                    # Playwright against the REAL integrated stack (docker compose up first); uses installed Chrome
```

| URL | What |
|---|---|
| http://localhost:5173 | Frontend (dev) |
| http://localhost:8000/api/v1/docs | API docs (Swagger) |
| http://localhost:8000/api/v1/health/ready | Real Registry and chain readiness |
| http://localhost:6060/swagger | Compellio Registry Swagger (dev only, no auth) |

Stop with `docker compose -f compose.dev.yaml stop`. **Do not use `down -v`**: it deletes the chain and Registry state, which orphans every published TAR.

## Documentation index
| Topic | Document |
|---|---|
| Official requirements | [docs/research/CHALLENGE_REQUIREMENTS.md](docs/research/CHALLENGE_REQUIREMENTS.md), [OFFICIAL_GUIDE_ANALYSIS.md](docs/research/OFFICIAL_GUIDE_ANALYSIS.md) |
| Compellio Registry | [docs/research/COMPELLIO_RESEARCH.md](docs/research/COMPELLIO_RESEARCH.md), [docs/compellio/](docs/compellio/) |
| Traceability | [docs/REQUIREMENTS_TRACEABILITY.md](docs/REQUIREMENTS_TRACEABILITY.md) |
| Scope and plan | [docs/MVP_SCOPE.md](docs/MVP_SCOPE.md), [docs/TASK_BOARD.md](docs/TASK_BOARD.md), [docs/RISK_REGISTER.md](docs/RISK_REGISTER.md) |
| Decisions | [docs/DECISION_LOG.md](docs/DECISION_LOG.md) |
| Collaboration | [CONTRIBUTING.md](CONTRIBUTING.md), [docs/collaboration/](docs/collaboration/) |
| Deployment | [docs/deployment/DEPLOYMENT.md](docs/deployment/DEPLOYMENT.md) |
| Status and handover | [docs/PROJECT_STATUS.md](docs/PROJECT_STATUS.md), [docs/HANDOVER.md](docs/HANDOVER.md) |

## Known limitations (by design)
A "verified" result means the displayed data equals the anchored checksum. It does **not** prove that the manufacturer's claims are true, that the physical item is genuine, or that the product complies with EU rules. The local chain is operated by us. TrustPass is designed to align with the direction of the EU ESPR Digital Product Passport rules and is **not** certified as compliant.

## Licence
To be decided by the team. Compellio components are GPL-3.0 and run as separate services.
