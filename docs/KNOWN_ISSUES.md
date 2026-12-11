# Known Issues

Upstream behaviours of DCAP.Web `v0.0.9` (source `341ddd7`). KI-01, KI-02, KI-06 and KI-07 were **reproduced on 2026-12-08** (docs/testing/COMPELLIO_SMOKE_TEST.md).

| ID | Sev | Description | Repro | Expected | Actual (from source) | Workaround | Status |
|---|---|---|---|---|---|---|---|
| KI-01 | High | Registry hashes the raw body, not JCS | POST pretty-printed JSON | SHA-256(JCS) | SHA-256(raw text): **reproduced** | Send JCS bytes | Mitigated by design (CP-10) |
| KI-02 | High | A failed on-chain `push` is swallowed on PUT | Stop anvil, then PUT | Error | **Reproduced:** 201, v3 recorded, chain still at 2 | Verify on-chain after every write; store `onchain_index` | Mitigated by design (CP-13) |
| KI-03 | Med | `/version/canonicalized/` does not canonicalise | GET it | JCS text | Raw text | Do not use it | Open |
| KI-04 | Low | DELETE is a no-op | DELETE /TAR/{id} | Archived | Nothing happens | Revoke through a new version | Open |
| KI-05 | Med | No authentication on the Registry | Any client can POST | — | — | Internal network only | Open |
| KI-06 | High | Parallel POSTs lose index entries | 2 concurrent POSTs | 2 indexed TARs | Both 201, only 1 found in index (reproduced) | Single worker + advisory lock | Mitigated by design (CP-17) |
| KI-07 | High | API version ≠ on-chain index after a silent failure | CP-13 then a PUT | v4 ↔ idx 3 | v4 ↔ idx 2 (reproduced) | Store `onchain_index` per version | Mitigated by design (CP-13c) |
| KI-08 | Low | `/find` returns one entry per version | find by passportId | unique TARs | duplicates | Deduplicate by `id` | Open |
| KI-09 | Low | POST failure returns a 500 plain-text .NET stack trace | chain down | problem JSON | text/plain trace | Treat any 5xx as FAILED or UNKNOWN; never show it to users | Open |
| KI-10 | Low | Login throttle and sessions are per API process | restart API or run 2 replicas | shared limit, revocable sessions | counters reset on restart; logout only clears the cookie | Single API process in the MVP; 8 h token TTL | Accepted (documented) |
| KI-11 | Low | Albanian dates shown in English in the Claude built-in browser | `sq` locale | `8 dhj 2026` | `Dec 8, 2026` (`Intl.DateTimeFormat.supportedLocalesOf(['sq'])` is empty there) | Browser ICU limitation; check on a real phone (T-B05) | Open |
| KI-12 | Medium | QR codes must point to an address the phone can reach | scan a QR generated with `PUBLIC_APP_URL=localhost` | passport opens | phone cannot reach localhost | Integrated stack uses `DEMO_PUBLIC_APP_URL=http://<LAN-IP>:8080` (verified: QR encodes it); set it before printing QR codes | Mitigated in Phase 4; physical scan NOT_RUN (T-B05) |
| KI-13 | Low | Public verify is not rate-limited | many verify calls | throttled | each call does ~4 RPC reads + 1 Registry GET | Acceptable for a PoC on a local chain; add a limit or cache before a public deployment | Accepted (documented) |
| KI-14 | Low | Anvil persists state periodically, not per block | hard power-off of the PC while publishing | chain keeps every anchored version | up to 10 s of blocks lost (`--state-interval 10`; graceful `docker compose stop` writes everything); the DB/Registry could then reference a missing version → verify UNAVAILABLE/MISMATCH | Stop the stack gracefully; back up all three volumes together | Accepted (local chain) |
| KI-15 | Low | LAN IP comes from DHCP | router gives the PC a new IP | QR keeps working | new QR URLs change; printed QR codes break | Re-check the IP before the demo; reserve it in the router if possible | Open |
| KI-16 | Info | Two separate environments | open a dev TAR ID in the integrated stack | — | 404: dev and demo chains are separate (ADR-010/011) | Use the demo stack's own passports | By design |
| KI-17 | Low | E2E runs leave test products | `npm run e2e` | clean demo catalogue | each run adds an E2E-CHAIR-* product with real TARs v1+v2 to the demo stack | The demo uses the separate ORG-DEMO-03 organisation (`demo@`), which E2E never touches; never reset volumes | Mitigated (2026-12-11) |
| KI-18 | Low | Albanian numbers use a decimal point | public passport in sq | 6,5 kg | 6.5 kg (Chrome ICU has no full `sq` data) | Inputs accept both; display fix pending (UI audit F-16) | Open |
