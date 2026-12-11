# Phase 4 report: integrated deployment (T-A08)

**Date:** 2026-12-08. **Branch:** working tree on `feature/phase-3-publication` (51f81b3), **not committed** (see Git recommendation). **Status:** T-A08 complete except the physical phone scan (manual). **Gate approved by a human on 2026-12-08**; committed on `feature/phase-4-deployment` (not pushed).

## 1. Starting state (verified before any change)

| Item | Found |
|---|---|
| Branches | `main` = `origin/main` = `0ddb18d init`; `develop` **local only** at 0ddb18d (not on the remote); `feature/phase-2-products` = 301cde3; `feature/phase-3-publication` = 51f81b3 (contains 301cde3). Remote: `origin` → github.com/HygertaHulaj/StackNova_TrustPass (only `main`) |
| Working tree | clean |
| Running processes | Vite dev server :5173 (all interfaces), uvicorn :8000 (127.0.0.1), host publication worker (dev DB) |
| Containers | `trustpass-dev`: postgres (healthy), ethereum (healthy), registry-api, all bound to 127.0.0.1. Many unrelated, stopped projects (stacknova-*, grantflow, meetpoint, ml-learning-lab, dcap-web-example): **not touched** |
| Volumes | `trustpass-dev_postgres-data`, `trustpass-dev_anvil-state`, `trustpass-dev_registry-data` (+ unrelated projects' volumes, untouched) |
| Dev chain | Anvil chain ID 31337; demo passport `TP-JY7815M6W1` (v1, v2), TAR contract `0x2279b7a0a67db372996a5fab50d91eaa73d2ebe6` (environment data, not used in code) |
| Uploaded evidence storage | none (P1, not built) |
| Ports | 5173, 8000, 5432, 6060, 8545 in use; 8080 free |
| Network | Wi-Fi `192.168.1.7/24`, gateway 192.168.1.1, Windows profile Public; Docker Desktop firewall allow rules present |

## 2. Decision: separate integrated environment

The dev stack was **preserved untouched**. `compose.yaml` is a new Compose project `trustpass-demo` with its own networks, volumes and chain, instead of an include/override of `compose.dev.yaml`: the dev stack publishes Postgres/RPC/Registry on 127.0.0.1 for host tools and runs the worker on the host, while the deployment must publish only nginx and run its own single worker. Sharing the dev database would have put two workers on one queue. Consequence (ADR-010): demo TARs were created fresh on the demo chain. Recorded as [ADR-011](../decisions/ADR-011-integrated-deployment.md) (Proposed).

After all Phase 4 tests the dev passport still verifies: `TP-JY7815M6W1` v1 VERIFIED/MATCH, v2 VERIFIED/MATCH.

## 3. Research performed

| Source | Used for |
|---|---|
| router.vuejs.org, "HTML5 Mode" | nginx `try_files $uri $uri/ /index.html`; caveat: the server no longer returns 404, so the SPA keeps its catch-all route (it already had `/:pathMatch(.*)*`) |
| docs.docker.com, Compose startup order + `depends_on` + healthcheck reference | `service_healthy`, `service_completed_successfully` for the one-shot migration; Compose waits only for "running" without healthchecks |
| nginx.org `ngx_http_proxy_module` | `proxy_pass` without URI part passes the path unchanged; `proxy_read_timeout` default 60 s (page partly truncated in the fetch; behaviour confirmed by the tests below) |
| Upstream DCAP.Web compose (`infrastructure/compellio/upstream/docker-compose.yml`, commit 341ddd7) | same anvil flags (`--state`, `--preserve-historical-states`), env vars `DCAP__*`, `/data` volume; explorer not used by the app, so not included |
| `anvil --help` (pinned image) | `--state-interval <SECONDS>` exists; added so a hard kill loses ≤ 10 s of chain state |
| dcap-web container inspection | no curl/wget in the image → no container healthcheck; the API's readiness probe checks it |

## 4. What was built / changed

| File | Change |
|---|---|
| `compose.yaml` (new) | integrated stack, 7 services, 2 internal networks, 3 named volumes, only `web` published |
| `backend/Dockerfile` (new) | Python 3.12.16-slim (digest), deps pinned by `constraints.txt`, non-root, healthcheck, uvicorn `--proxy-headers` |
| `backend/constraints.txt` (new) | exact versions the suite passed with (pip freeze, minus pywin32) |
| `frontend/Dockerfile` (new) | node 24.23.0-alpine build (`npm ci`, `vue-tsc`, vite) → nginx 1.30.8-alpine |
| `infrastructure/nginx/default.conf`, `security-headers.conf` (new) | SPA fallback, `/api` proxy, `/healthz`, security headers, caching |
| `.dockerignore` (new) | allow-list build context (no `.env`, venv, node_modules, tests) |
| `infrastructure/scripts/acceptance_demo.py` (new) | 22-step acceptance journey through nginx incl. independent `cast` reads; `--recheck` mode |
| `backend/app/core/config.py` | `COOKIE_SECURE` override (needed: plain-HTTP LAN demo with `APP_ENV=demo`) + unit test |
| `.env.example` | `DEMO_*` placeholders; `.gitignore`: `backups/` |
| Docs | [DEPLOYMENT.md](../deployment/DEPLOYMENT.md), this report, ADR-011, B handover, status files |

No package versions were changed; no new runtime dependency was added.

## 5. Acceptance tests (real runs, 2026-12-08)

| # | Test | How | Result |
|---|---|---|---|
| 1 | Compose config valid | `docker compose config --quiet` | PASS |
| 2 | Images build | `docker compose build` (first attempt FAILED: nginx files excluded by `.dockerignore`; fixed) | PASS |
| 3 | Services start | `docker compose up -d`, `up -d --wait` exit 0 | PASS |
| 4 | Health | postgres, ethereum, api, web healthy; migrate Exited (0); registry-api/worker running | PASS |
| 5 | Migrations | migrate log: `-> 0001`, `0001 -> 0002` | PASS |
| 6 | Backend readiness | `/api/v1/health/ready` via nginx: blockchain chain id 31337 ok, registry HTTP 404 ok | PASS |
| 7 | Frontend | `/`, `/login`, `/app/products`, `/p/<id>`, unknown path → 200 text/html; `/assets/` → 404 | PASS |
| 8 | Worker | log `worker ready (registry=http://registry-api:8080 chain_id=31337)` | PASS |
| 9–10 | Registry + chain connectivity | readiness + real publish | PASS |
| 11 | Sign in (synthetic owner) | script via nginx; LAN origin `http://192.168.1.7:8080`: 200, cookie HttpOnly, SameSite=strict, Path=/api, no Secure; foreign Origin → 403 | PASS |
| 12 | Create product draft | `POST /products` 201 (new SKU) | PASS |
| 13–14 | Publish, real TAR | job SUCCEEDED; `urn:tar:eip155.31337:0x5fbd…0aa3` (TP-DFHZZ9B19W) | PASS |
| 15 | Public passport | `/p/TP-DFHZZ9B19W` opened directly at 375 px from `http://192.168.1.7:8080`, and after browser refresh (F5): renders, "Verified" | PASS |
| 16 | Independent checksum | `cast call <contract> getChecksum(uint256)(bytes32) <index>` inside the ethereum container == anchored checksum, v1 and v2 | PASS |
| 17 | QR | SVG + PNG served; served SVG is byte-identical to `segno.make("http://192.168.1.7:8080/p/TP-DFHZZ9B19W", error="m")` (QR version 3, level M) | PASS |
| 18 | Publish v2 | lifecycle event + PUT, kind UPDATE, SUCCEEDED | PASS |
| 19 | Previous version | `?version=1` → `isCurrent=false`, VERIFIED, Registry copy MATCH | PASS |
| 20 | Tamper | MISMATCH, `changedFields=['product.weightGrams']`; stored record still VERIFIED | PASS |
| 21 | Restart, volumes kept | `docker compose down` (no `-v`) + `up -d`; volumes listed before restart | PASS |
| 22–23 | Same passport, both versions | `--recheck TP-DFHZZ9B19W`: 5/5 (VERIFIED + independent cast, v1 and v2) | PASS |
| 24 | Still functional | full journey again after restart: 22/22, new passport TP-B11JMAQ83S | PASS |
| — | Single writer | `docker compose run --rm --no-deps worker` → exit 1 "another publication worker holds the lock" | PASS |
| — | Exposure | `docker compose ps`: only `web 0.0.0.0:8080->80`; postgres/api/worker show no host binding; registry/ethereum none | PASS |
| — | Bundle secrets | grep for JWT/seed/DB password/Anvil key in `/usr/share/nginx/html` → none | PASS |
| — | Physical phone scan | — | **NOT_RUN (manual, Developer B; T-B05)** |
| — | Backup/restore drill | — | NOT_RUN (documented procedure only) |
| — | Failure injection (registry/chain down in the deployment) | — | NOT_RUN (covered by unit/DB tests with fakes in Phase 3) |

Demo-environment data created: TP-DFHZZ9B19W (v1, v2) and TP-B11JMAQ83S (v1, v2), plus the seeded DEMO-CHAIR-001 draft (unpublished). 4 jobs, all SUCCEEDED; 4 passport_versions.

### Regression suites (re-run after the Phase 4 changes)

| Suite | Result |
|---|---|
| Backend `pytest` | **89 passed**, 3 deselected (88 + new `COOKIE_SECURE` test); 1 third-party deprecation warning (starlette TestClient/httpx) |
| Backend `pytest -m compellio` (dev stack) | **3 passed** |
| ruff check, ruff format --check, mypy strict, `alembic check` | clean |
| Frontend `vue-tsc`, `vitest`, `vite build` | clean; **26 passed** (8 files); build OK |

## 6. Git integration recommendation

- Both commits form one dependency chain (`0ddb18d → 301cde3 → 51f81b3`) and `develop` has nothing else, so **one PR from `feature/phase-3-publication` into `develop` containing both commits** is the simplest correct option. `develop` must be pushed first because it exists only locally.
- Commit the Phase 4 work on a **new branch** `feature/phase-4-deployment` cut from the current head, and open a second PR into `develop` after the first is merged (or stacked on it), so reviews stay small.
- Review of both commits: no `.env`, no `.pem/.key`, no database dumps, chain state, `dist/` or `node_modules`. The only private-key literal is the **publicly known Anvil key #0** in `compose.dev.yaml` and the vendored upstream compose (documented, local chain only). Other 64-hex strings are checksums in Registry examples. The only password literal is the synthetic test-DB password in `tests/db/conftest.py`. Largest files are generated (package-lock 115 kB, OpenAPI 92 kB, api.d.ts 70 kB): expected.

Commands (only when approved):

```powershell
git switch -c feature/phase-4-deployment
git add -A
git commit -m "feat: phase 4 integrated docker deployment"
git push -u origin develop
git push -u origin feature/phase-3-publication
gh pr create --base develop --head feature/phase-3-publication --title "Phase 2-3: products, publication, public passport and verification" --body-file docs/collaboration/PR_PHASE_2_3.md
git push -u origin feature/phase-4-deployment
```

PR description draft: [docs/collaboration/PR_PHASE_2_3.md](../collaboration/PR_PHASE_2_3.md).

## 7. Pending architecture decisions (not changed: human decision)

### ADR-005 Immutable published versions: **recommend Accept**
- **Proposal / implemented:** identical. `passport_versions` insert-only via trigger `trg_passport_versions_immutable`; `passports.current_version` is the only moving pointer; canonical bytes stored and served.
- **Alternatives:** (a) mutable versions with an audit log; (b) no stored copy, re-derive from the Registry; (c) app-level immutability only.
- **Benefits:** the public page always shows exactly what was anchored; old versions stay verifiable; DB-enforced, tested (UPDATE and DELETE both rejected).
- **Risks:** fixing a mistake requires a new version; a superuser can disable the trigger; storage grows per version (negligible).
- **Security:** blocks accidental or app-level rewrites, not a DB superuser; chain verification still detects any change.
- **Docker impact:** none beyond running migration 0002 (done by `migrate`); the trigger travels with the schema; backups must keep DB, chain and Registry volumes consistent.
- **Future:** revocation must be a new state on `passports`, not an update of versions; GDPR-style erasure would need a separate, explicit procedure.

### ADR-006 Serialised publication queue: **recommend Accept, with the path amended**
- **Proposal vs implemented:** as proposed, except the endpoint is `POST /products/{id}/publish` (the passport row is created at first publish) and the nonce field is `publicationId`. The ADR text still says `/passports/{id}/publish` and `publicationJobId`: correct the text when accepting.
- **Alternatives:** synchronous publish in the request; Celery/Redis or another broker; parallel workers with a Registry-side lock.
- **Benefits:** honours the guide's "one TAR at a time"; ambiguous writes are never auto-retried; survives API restarts; no extra infrastructure.
- **Risks:** throughput one TAR per ~4–5 s; UNKNOWN jobs need a human click; an operator could start a second worker against the same DB (it refuses: advisory lock, tested in Docker).
- **Security:** only the worker holds Registry write access in practice (the Registry itself has no auth, so isolation is by network); external calls outside DB transactions avoid long locks.
- **Docker impact:** exactly one `worker` service, `stop_grace_period 150s`, `restart: unless-stopped`; never `--scale worker=2`; never run the host worker against the demo DB.
- **Future:** a real network (Etherlink) needs longer timeouts and possibly an automatic reconciliation sweep; the design already allows it.

## 8. Remaining blockers and next steps

- **Manual:** physical phone QR scan on the same Wi-Fi (T-B05, MOB-01). Instructions: DEPLOYMENT.md "Phone access".
- **Human decisions:** Phase 4 gate; ADR-005, ADR-006, ADR-011 acceptance; push/PR approval.
- **Known limitations:** no TLS; public Anvil key on the local chain; backup/restore not drilled; LAN IP is DHCP (KI-15).
- **Research R-01…R-03** are independent of deployment and can run in parallel now (B: R-01, R-02; A or B: R-03), feeding T-S06 (report, 30 % of the score).
- Not started (P1, needs approval): revocation, evidence upload, CI.
