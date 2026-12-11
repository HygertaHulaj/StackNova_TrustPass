# Integrated deployment (T-A08): `compose.yaml`

**State:** implemented and tested on 2026-12-08 (Docker 29.9.3, Compose v5.7.1, Windows 11). Results: [PHASE_04_DEPLOYMENT.md](../phases/PHASE_04_DEPLOYMENT.md).

One command starts the whole PoC: PostgreSQL, migrations, FastAPI, the publication worker, the Vue build behind nginx, the Compellio Registry (dcap-web) and the local Anvil chain. **Only nginx publishes a port.**

## Two environments, deliberately separate

| | Development (`compose.dev.yaml`) | Integrated demo (`compose.yaml`) |
|---|---|---|
| Compose project | `trustpass-dev` | `trustpass-demo` |
| What runs in Docker | postgres, ethereum, registry-api | postgres, ethereum, registry-api, migrate, api, worker, web |
| API / worker / frontend | on the host (uvicorn, `python -m app.workers.publication`, Vite :5173) | containers |
| Published ports | 5432, 8545, 6060 on 127.0.0.1 | **only** web: `0.0.0.0:8080` (configurable) |
| Volumes | `trustpass-dev_postgres-data`, `_anvil-state`, `_registry-data` | `trustpass-demo_postgres-data`, `_anvil-state`, `_registry-data` |
| Chain | Anvil 31337, own state | Anvil 31337, **own, separate** state |

They share nothing (no network, volume or database), so both can run at once and **each has exactly one worker on its own queue**. A TAR created in one does not exist in the other (ADR-010): the demo environment gets its own demo passports. Never point a host-run worker at the demo database.

## Architecture

```mermaid
flowchart LR
  phone[Phone / browser] -->|":8080"| web["web: nginx 1.30.8<br/>SPA + /api proxy"]
  subgraph backend network
    web --> api["api: FastAPI (uvicorn)"]
    api --> pg[(postgres 17)]
    worker["worker: the ONLY Registry writer"] --> pg
    migrate["migrate: alembic upgrade head<br/>(one-shot)"] --> pg
    api -->|"GET (verify copy)"| reg
    worker -->|"POST/PUT TAR"| reg
  end
  subgraph chain network
    reg["registry-api: dcap-web v0.0.9<br/>(no auth, signing key)"] --> eth["ethereum: anvil 31337"]
    api -->|"eth_call (read)"| eth
    worker -->|"eth_call (read)"| eth
  end
```

Startup order (Compose `depends_on`): postgres healthy → migrate completes successfully → api + worker; ethereum healthy → registry-api → api/worker; api healthy → web. Compose waits for "healthy" only where a healthcheck exists (docs.docker.com/compose/how-tos/startup-order).

## Services

| Service | Image | Healthcheck | Restart | Notes |
|---|---|---|---|---|
| postgres | `postgres:17.12-alpine` (digest-pinned) | `pg_isready` | unless-stopped | not published |
| ethereum | `foundry:stable` (digest from Phase 1) | `cast chain-id` | unless-stopped | `--state /state/anvil.json --state-interval 10` (see Persistence) |
| registry-api | `dcap-web:v0.0.9` (digest from Phase 1) | none (image has no curl/wget); probed by `/api/v1/health/ready` | unless-stopped | holds the signing key; never published |
| migrate | `trustpass-backend:demo` | n/a | no | `alembic upgrade head`, then exits 0 |
| api | `trustpass-backend:demo` | `GET /api/v1/health/live` | unless-stopped | uvicorn with `--proxy-headers` (client IP for the login throttle) |
| worker | `trustpass-backend:demo` | disabled (no HTTP) | unless-stopped | `stop_grace_period: 150s` so an in-flight write finishes; a 2nd instance exits 1 (advisory lock) |
| web | `trustpass-web:demo` (node 24.23.0 build → nginx 1.30.8) | `GET /healthz` | unless-stopped | the only published port |

Images: [backend/Dockerfile](../../backend/Dockerfile) (Python 3.12.16-slim, non-root uid 10001, dependency versions from `backend/constraints.txt` = the versions the test suite passed with), [frontend/Dockerfile](../../frontend/Dockerfile) (multi-stage, `npm ci`), [infrastructure/nginx/default.conf](../../infrastructure/nginx/default.conf).

## Configuration (`.env`, git-ignored; template in `.env.example`)

| Variable | Required | Used by | Meaning |
|---|---|---|---|
| `DEMO_POSTGRES_PASSWORD` | yes | postgres, backend | DB password (secret) |
| `DEMO_JWT_SECRET` | yes | api | ≥ 32 chars; sessions are signed with it (secret) |
| `SEED_DEMO_PASSWORD` | for seeding | api (seed command) | password of the synthetic demo users |
| `DEMO_PUBLIC_APP_URL` | yes for phones | api | base URL encoded in QR codes, e.g. `http://<LAN-IP>:8080`; also added to the allowed Origins |
| `DEMO_HTTP_PORT` | no (8080) | web | published port |
| `DEMO_HTTP_BIND` | no (0.0.0.0) | web | `127.0.0.1` keeps the app on this machine only |
| `DEMO_COOKIE_SECURE` | no (false) | api | must be `false` on plain HTTP (browsers drop Secure cookies on `http://` except localhost); `true` behind HTTPS |
| `DEMO_DCAP_PRIVATE_KEY` | no | registry-api | unset = public Anvil key #0, **local chain only** |

Generate secrets: `python -c "import secrets;print(secrets.token_urlsafe(48))"`. Inside the containers the URLs use service names (`postgres`, `registry-api:8080`, `ethereum:8545`); they are set in `compose.yaml`, not in `.env`.

## Start, initialise, stop

PowerShell (Windows) and bash (Linux/macOS) are identical here:

```powershell
docker compose up -d --build --wait          # build images, start everything, wait for healthchecks
docker compose ps                            # migrate shows "Exited (0)": that is expected
docker compose exec api python -m app.scripts.seed     # once: synthetic demo org, users, DEMO-CHAIR-001 draft
curl http://localhost:8080/api/v1/health/ready         # {"status":"ready", ...} = Registry + chain reachable
```

Open http://localhost:8080 and sign in as `owner@demo-furniture.example` (password = `SEED_DEMO_PASSWORD`). Publish from the product editor's Review step.

Scripted demo initialisation and acceptance check (creates a new product and **real** TARs v1 + v2 on the demo chain):

```powershell
backend/.venv/Scripts/python infrastructure/scripts/acceptance_demo.py             # Linux/macOS: backend/.venv/bin/python
backend/.venv/Scripts/python infrastructure/scripts/acceptance_demo.py --recheck TP-XXXXXXXXXX
```

Stop / restart (volumes are kept by all of these):

```powershell
docker compose stop            # stop containers
docker compose start           # start them again
docker compose restart worker  # one service
docker compose down            # remove containers + networks, KEEP volumes
docker compose up -d --wait    # recreate
```

**Never** `docker compose down -v` or `docker volume rm trustpass-demo_*` without team approval: it deletes the chain, the Registry index and the database, and every printed QR code then leads to "not found".

Update after code changes: `docker compose up -d --build --wait` (migrate runs again; Alembic is idempotent).

## Networking and security

- `backend` network: web, api, worker, migrate, postgres, registry-api. `chain` network: registry-api, ethereum, api, worker. nginx cannot reach Anvil.
- Published: only `web` (`docker compose ps` → `web 0.0.0.0:8080->80/tcp`). PostgreSQL, the Registry (no authentication, guide p.2) and the RPC have no host ports.
- nginx: `/api/` → `http://api:8000` (no URI part, so the path is passed unchanged); everything else `try_files $uri $uri/ /index.html` (Vue Router HTML5 mode, router.vuejs.org). Unknown paths render the SPA's own "not found" page. Headers: `nosniff`, `X-Frame-Options DENY`, `Referrer-Policy same-origin`, `Permissions-Policy`; `server_tokens off`; body limit 128 kB.
- The SPA calls relative `/api/...`; the bundle contains no secrets or backend URLs (checked: no JWT/DB/seed/key strings in `/usr/share/nginx/html`).
- Session cookie: HttpOnly, SameSite=Strict, Path=/api; Secure follows `DEMO_COOKIE_SECURE`. State-changing requests from a foreign `Origin` get 403.
- The signing key is only in the registry-api environment. The default is the publicly known Anvil key: acceptable only because the chain is local.
- No TLS: this is a LAN demo. A public deployment needs HTTPS in front of nginx, `DEMO_COOKIE_SECURE=true`, a non-default key and a real network (out of PoC scope).

## Persistence, backup and restore

| Data | Volume | Notes |
|---|---|---|
| Database | `trustpass-demo_postgres-data` | products, passports, versions, jobs, audit |
| Chain | `trustpass-demo_anvil-state` | `anvil.json`, written on graceful stop and every 10 s (`--state-interval`) |
| Registry index + copies | `trustpass-demo_registry-data` | `TARReceipts.csv` + one JSON per TAR |

All three must stay consistent: restoring one without the others breaks verification. Uploaded evidence does not exist (P1, not built).

Backup (stack stopped so Anvil has flushed its state):

```powershell
docker compose stop
mkdir backups
foreach ($v in "postgres-data","anvil-state","registry-data") { docker run --rm -v "trustpass-demo_${v}:/v:ro" -v "${PWD}/backups:/b" alpine:3 tar czf "/b/$v.tgz" -C /v . }
docker compose start
```

```bash
docker compose stop && mkdir -p backups
for v in postgres-data anvil-state registry-data; do docker run --rm -v "trustpass-demo_$v:/v:ro" -v "$PWD/backups:/b" alpine:3 tar czf "/b/$v.tgz" -C /v .; done
docker compose start
```

Restore = stop, then extract each archive into its (empty) volume with the same `docker run ... tar xzf`, then start. `backups/` holds secrets and runtime data; it is git-ignored. Backup and restore were **not** exercised in Phase 4 (only restart persistence was).

## Phone access (QR codes)

1. Find the PC's Wi-Fi address: PowerShell `Get-NetIPConfiguration | Where-Object IPv4DefaultGateway` (Linux `ip -4 addr`, macOS `ipconfig getifaddr en0`). On 2026-12-08 it was `192.168.1.7` (DHCP: it can change; re-check before a demo).
2. Set `DEMO_PUBLIC_APP_URL=http://<that IP>:8080` in `.env`, then `docker compose up -d` (api is recreated). QR codes are generated on request, so existing passports immediately get the new URL; **printed** QR codes do not change, so print only after the final address is fixed.
3. Phone and PC on the same Wi-Fi; guest networks or "AP/client isolation" block device-to-device traffic.
4. Windows Firewall: Docker Desktop installs inbound "Allow" rules for `com.docker.backend.exe` (present on this machine for the Public profile). If the phone cannot connect, check them in "Windows Defender Firewall → Allowed apps" rather than opening extra ports.
5. On the phone open `http://<IP>:8080/` first, then scan the QR shown in the publish panel or `http://<IP>:8080/api/v1/public/passports/<publicId>/qr.png`.

Only port 8080 is needed. Do not publish 5432, 6060 or 8545 for phone tests.

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| `set DEMO_JWT_SECRET ... in .env` on `up` | required variables missing: copy them from `.env.example` and fill them |
| `/health/ready` 503 `registry unreachable` | registry-api still starting (~5 s) or crashed: `docker compose logs registry-api` |
| Port 8080 in use | set `DEMO_HTTP_PORT` (and the port in `DEMO_PUBLIC_APP_URL`) |
| Sign-in works on localhost but not from the phone | `DEMO_COOKIE_SECURE` must be false on http; `DEMO_PUBLIC_APP_URL` must be the exact origin the phone uses (Origin check) |
| Publish stays QUEUED | worker not running: `docker compose ps worker`, `docker compose logs worker` |
| Job UNKNOWN | the write outcome is ambiguous: use "Check the registry" in the app; never re-send by hand |
| worker logs "another publication worker holds the lock" | a second worker on the same DB; only one may run |
| Verify UNAVAILABLE after a hard power-off | Anvil lost up to 10 s of state; see KI-14 |
| Logs | `docker compose logs -f api worker web` |
