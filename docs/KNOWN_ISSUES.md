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
| KI-12 | Medium | QR codes in dev point to localhost | scan the dev QR with a phone | passport opens | phone cannot reach `localhost:5173` | Set `PUBLIC_APP_URL` to a reachable address (LAN IP or deployment URL) before printing QR codes; QR URLs never change afterwards only if this is set correctly from the start | Open (T-A08/T-B05) |
| KI-13 | Low | Public verify is not rate-limited | many verify calls | throttled | each call does ~4 RPC reads + 1 Registry GET | Acceptable for a PoC on a local chain; add a limit or cache before a public deployment | Accepted (documented) |
