# ADR-011 — Integrated deployment as a separate Compose project

- **Status:** Proposed
- **Context:** T-A08 needs one command that starts the whole PoC with only the web entry point published. The development stack (`compose.dev.yaml`) publishes Postgres, RPC and Registry on 127.0.0.1 for host tools, runs API, worker and Vite on the host, and its chain holds the team's dev passports.
- **Decision:** `compose.yaml` defines project `trustpass-demo` with all services (postgres, ethereum, registry-api, migrate, api, worker, web), its own `backend` and `chain` networks and its own volumes. Only nginx is published (`DEMO_HTTP_BIND:DEMO_HTTP_PORT`, default `0.0.0.0:8080`). Same pinned Registry/Anvil images as Phase 1; Anvil adds `--state-interval 10`. `COOKIE_SECURE` (default false in this file) allows the plain-HTTP LAN demo.
- **Alternatives:** (a) `include:`/override of `compose.dev.yaml`: would share the dev database and queue, so two workers on one queue, and keep internal ports published; (b) one compose file with profiles: same sharing problem; (c) external Registry project joined by a shared network: more moving parts.
- **Trade-offs:** two environments mean two chains: demo TARs differ from dev TARs (ADR-010) and must be created by `infrastructure/scripts/acceptance_demo.py` or through the UI. Images are built locally (no registry push).
- **Security:** Registry (no auth, signing key) and RPC are internal only; no TLS (LAN demo); the default signing key is the public Anvil key, acceptable only on the local chain.
- **Consequences:** never run `down -v`; back up all three volumes together; set `DEMO_PUBLIC_APP_URL` before printing QR codes.
