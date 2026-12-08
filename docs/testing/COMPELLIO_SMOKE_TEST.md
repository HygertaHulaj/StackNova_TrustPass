# Compellio Smoke Test — Phase 1 proof of integration

| Field | Value |
|---|---|
| Date | 2026-12-08 |
| Environment | Developer A workstation, Windows 11, Docker Desktop 29.9.3 (WSL2) |
| Stack | **Unmodified** upstream `docker-compose.yml` from DCAP.Web @ `341ddd7`, copied to `infrastructure/compellio/upstream/` |
| Images (digests) | `ghcr.io/compellio/dcap-web:latest` = `v0.0.9` = `sha256:669f9feea1c933cd965dba083539199bd2d40cd6667c8153e91dce1445d3b2fc`; `ghcr.io/foundry-rs/foundry:stable` = `sha256:043752653d5be351c71709091b3db97c4421c907eb40ea294195e7f532aadf46` (cast 1.5.1-stable); `otterscan/otterscan:latest` = `sha256:7636f835…cc9` |
| Client | Python 3.12.10, httpx 0.29.0, rfc8785 0.1.4, web3 8.0.0 |
| Script | `infrastructure/compellio/scripts/compellio_proof.py` (CP-02…CP-17); CP-13, CP-15, CP-16 and CP-18 were run by hand (commands below) |
| Evidence | `contracts/examples/compellio/*.json`, `proof-results.json` |
| Proof TAR | `urn:tar:eip155.31337:0x5fbdb2315678afecb367f032d93f642f64180aa3` (local only; meaningless on other machines) |

All payloads are synthetic test data.

## Results

| Test | What | Expected | Actual | Status |
|---|---|---|---|---|
| CP-01 | `docker compose up -d` | 3 services up | registry-api, ethereum, explorer all Up; ports 6060→8080, 8545, 5100→80 | PASS |
| CP-02 | Chain ID; Swagger | 31337; 200 | 31337; `/swagger/index.html` 200; 14 operations, matching the source review (saved to `registry-swagger-v1.json`) | PASS |
| CP-03 | POST JCS bytes (with ë, ç) | 201 + fields | 201; keys `_sdHashes, checksum, data, id, receipt, version`; **4.53 s** | PASS |
| Q-P1-4 | TAR ID format | — | `urn:tar:eip155.31337:0x5fbdb…0aa3`: **`0x` prefix, lowercase** (the guide's example omits `0x`) | INFO |
| CP-09a | Registry `checksum` = SHA-256(JCS) when we send JCS | equal | equal (Registry returns `0x` + UPPERCASE hex) | PASS |
| Q-P1-8 | Does `data` escape non-ASCII? | — | **No.** Raw UTF-8 is returned | INFO |
| CP-04 | GET with raw `:` and with `%3A` | 200 / 200 | 200 / 200 | PASS |
| CP-08a/b | `totalVersions()` = 1; `getChecksum(0)` = v1 checksum | equal | equal; owner = Anvil account #0; `dataUri(0)` = `https://registry.example.com/0x5fbd…0aa3`; contract code is 5,727 bytes | PASS |
| CP-05 | PUT a v2 (added lifecycle event) | 201, v2, same ID | 201, v2, same ID; **0.11 s** | PASS |
| CP-06 | v1 still readable, latest = v2 | yes | yes; v1 `data` unchanged | PASS |
| CP-06b | `/version/raw/{id}:1` returns the bytes we sent | equal | byte-identical JCS text | PASS |
| CP-07 | Error codes | 404 / 400 / 404 | missing version 404; non-numeric version 400 body `"VersionIsNotANumber"`; unknown TAR 404 | PASS |
| CP-08c/d | After the update: total = 2, API vN ⇔ `getChecksum(N-1)` | yes | yes | PASS |
| CP-08e | `getChecksum(2)` when 2 versions exist | revert | `ContractLogicError: execution reverted: TAR: version does not exist` | PASS |
| **CP-10** | POST a **pretty-printed** body | Registry hashes raw bytes | registry = sha256(raw) = `b963…`; sha256(JCS) = `3c6c…`. **Confirms C-2: the Registry hashes the request bytes, not JCS.** | PASS (confirms the hazard) |
| CP-11a/b/c | Change name / composition / lifecycle event in a copy | mismatch | all three differ from the on-chain value | PASS |
| CP-12 | Reorder keys, then JCS | still equal | equal | PASS |
| CP-12b | JCS(parse(Registry `data`)) = on-chain | equal | equal (Unicode safe) | PASS |
| CP-14 | Profile TAR, then a record with `@context` = profile TAR ID | 201 / 201 | 201 / 201 | PASS |
| **CP-17** | 2 **parallel** POSTs | — | both 201 with 2 distinct contracts, but **only 1 of the 2 is in the Registry index** afterwards. **One TAR was lost from the off-chain index.** | INFO (confirms we must serialise) |
| CP-REC | `POST /find {"q": passportId}` for reconciliation | finds our TAR | 200, finds it. **It returns one entry per version (duplicates)**, so deduplicate by ID | PASS |
| **CP-13a** | **PUT with the chain stopped** | error | **HTTP 201, `version: 3`, after 9.0 s.** On-chain `totalVersions` stayed **2**. **Confirms C-5 / KI-02.** | PASS (confirms the hazard) |
| CP-13b | POST with the chain stopped | error | HTTP 500 after 3.9 s, `System.Exception: Contract deployment failed… RpcClientUnknownException … eth_estimateGas` (plain-text stack trace) | PASS |
| **CP-13c** | PUT after the chain recovers | — | API returns **version 4**; on-chain total = 3, `getChecksum(2)` = v4 checksum. **The API version and the on-chain index stay offset after a silent failure.** | INFO (design impact) |
| CP-15 | Graceful `docker compose stop` + `up -d` | data persists | v1 still readable (200); `getChecksum(0)` unchanged | PASS |
| CP-16 | `docker compose kill ethereum` (SIGKILL) + up | unknown | contract code present, `totalVersions` = 3, block 8. **State survived this time.** This is not guaranteed, so we still stop gracefully. | INFO |
| CP-18 | `latest` vs `v0.0.9` digest | — | identical `sha256:669f9fee…` → **pin `v0.0.9@sha256:669f…`** | PASS |

## Commands for the manual tests

```bash
cd infrastructure/compellio/upstream
docker compose stop ethereum
curl -X PUT  http://localhost:6060/api/v1/TAR/$TAR -H "Content-Type: application/json" -d '{"probe":"chain-down-put"}'   # → 201 v3 (!)
curl -X POST http://localhost:6060/api/v1/TAR      -H "Content-Type: application/json" -d '{"probe":"chain-down-post"}'  # → 500
docker compose start ethereum
docker compose exec -T ethereum cast call $ADDR "totalVersions()(uint256)" --rpc-url http://localhost:8545             # → 2
docker compose stop && docker compose up -d                       # graceful restart
docker compose kill ethereum && docker compose up -d ethereum     # hard kill
```

## Answers to the Phase 1 questions

| Q | Answer (by experiment) |
|---|---|
| Q-P1-1 | **Yes.** When we send JCS bytes, Registry checksum = on-chain = SHA-256(JCS), including Albanian characters. |
| Q-P1-2 | A raw `:` works, and so does `%3A`. |
| Q-P1-3 | Yes, **but only while no on-chain write has failed** (CP-13c). We store the actual on-chain index per version instead of computing it. |
| Q-P1-4 | `urn:tar:eip155.31337:0x<40 lowercase hex>` |
| Q-P1-5 | POST: 500 with a text stack trace. PUT: **201 with a phantom version** (silent failure). |
| Q-P1-6 | POST about 4.5 s (two hard-coded 2 s sleeps); PUT about 0.1 s on Anvil, about 9 s when the RPC is down. Client timeout 120 s. |
| Q-P1-7 | It survived a graceful restart and, this time, a SIGKILL. |
| Q-P1-8 | No escaping of non-ASCII characters in `data`. |
| Q-P1-9 | Profiles work: a record can reference a profile TAR in `@context`. Practical as P1. |
| Q-P1-10 | web3.py 8.0.0 works with the DCAPv2 read ABI. |
