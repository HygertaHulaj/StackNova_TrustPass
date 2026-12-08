# Phase 0 — Research, Environment Audit and Shared Architecture

**Date:** 2026-12-08. **Status:** PARTIALLY COMPLETE (see the gate below).

## What was done

- Audited the repository (empty, no commits) and the tooling ([ENVIRONMENT_AUDIT.md](../ENVIRONMENT_AUDIT.md)).
- Read the full Challenge 2 PDF and all 3 pages of the Getting Started guide ([CHALLENGE_REQUIREMENTS.md](../research/CHALLENGE_REQUIREMENTS.md), [OFFICIAL_GUIDE_ANALYSIS.md](../research/OFFICIAL_GUIDE_ANALYSIS.md)).
- Inspected the source of DCAP.Web, dcap-token-smart-contract and dcap-asset-explorer at pinned commits ([COMPELLIO_RESEARCH.md](../research/COMPELLIO_RESEARCH.md)).
- Found 11 contradictions or hazards between the guide and the code. Three are high risk: the hash input (C-2), version indexing (C-3), and silent on-chain update failure (C-5).
- Defined MVP scope, architecture, requirements matrix, risks, task board, Git workflow and ADRs.

## Deliberately deferred (time-box, critical path first)

ESPR, GS1, CIRPASS, UNTP and W3C standards research, competitor research and Kosovo market research **did not start**. They feed the 30 % adoption score and the report, not the Compellio proof. They are scheduled as tasks R-01…R-03 on the [TASK_BOARD](../TASK_BOARD.md), time-boxed and run in parallel with implementation.

## Phase 1: Compellio proof plan

Run against the **unmodified upstream compose** first, in `infrastructure/compellio/upstream/`. Record every request and response, sanitised, in `contracts/examples/compellio/` and the results in `docs/testing/COMPELLIO_SMOKE_TEST.md`.

| Test | Step | Expected (from source) | Resolves |
|---|---|---|---|
| CP-01 | `docker compose up -d`; `docker compose ps` | registry-api, ethereum and explorer are running | env |
| CP-02 | `cast chain-id --rpc-url http://localhost:8545`; `curl localhost:6060/swagger/index.html` | 31337; Swagger HTML | C-1 |
| CP-03 | `POST /api/v1/TAR` with the **JCS bytes** of a synthetic passport, including Albanian characters (ë, ç) | 201, `id`, `receipt`, `checksum`, `version:1` | Q-P1-1 |
| CP-04 | `GET /api/v1/TAR/{id}` with a raw `:` and with `%3A` | 200 with the same data | Q-P1-2 |
| CP-05 | `PUT /api/v1/TAR/{id}` with v2 | 201, `version:2` | |
| CP-06 | `GET /version/{id}:1`, `/version/{id}:2`, `/version/raw/{id}:1` | v1 is still available | |
| CP-07 | `GET /version/{id}:9`, `/version/{id}:x` | 404, 400 | error format |
| CP-08 | `cast call <addr> "totalVersions()(uint256)"`; `"getChecksum(uint256)(bytes32)" 0` and `1` | 2; index 0 = v1 checksum | **C-3** |
| CP-09 | Python: `sha256(rfc8785.dumps(payload))` | equals the Registry `checksum` and on-chain index 0 | **C-2** |
| CP-10 | POST the same payload **pretty-printed** (not JCS) | Registry checksum ≠ JCS checksum, which confirms that raw bytes are hashed | **C-2** |
| CP-11 | Change one field in a copy and recompute | ≠ on-chain → MISMATCH | tamper |
| CP-12 | Reorder keys in a copy and recompute with JCS | = on-chain → still VERIFIED | JCS |
| CP-13 | Stop anvil (`docker compose stop ethereum`) and call PUT | Error behaviour of the Registry. **Does it return 201 anyway?** | **C-5** |
| CP-14 | Root profile and DPP profile TARs per README "Data initialization", then a record with `@context` = the profile ID | 201 for each | OPT-01 |
| CP-15 | `docker compose stop` (graceful), then `up -d`; repeat CP-04, CP-06 and CP-08 | Records and on-chain checksums survive | persistence |
| CP-16 | `docker compose kill ethereum`, then up | Document whether the state is lost | risk RK-05 |
| CP-17 | Concurrency: two POSTs at the same time | Document what goes wrong; this justifies serialisation | G-12 |
| CP-18 | Compare the `latest` and `v0.0.9` image digests | Pin decision | C-11 |

### Exact questions Phase 1 must answer

1. **Q-P1-1** Is the Registry checksum equal to `SHA-256(JCS(payload))` when we send JCS bytes, including non-ASCII characters?
2. **Q-P1-2** Must the `:` in the TAR ID be URL-encoded in paths?
3. **Q-P1-3** Is the on-chain version index API version minus 1?
4. **Q-P1-4** What is the exact TAR ID address format (`0x` prefix, letter case)?
5. **Q-P1-5** What does the Registry return when the chain is down during POST, and during PUT?
6. **Q-P1-6** How long do POST and PUT take, so we can size timeouts?
7. **Q-P1-7** Does Anvil state survive a graceful restart, and a kill?
8. **Q-P1-8** Does `data` in responses escape non-ASCII characters?
9. **Q-P1-9** Is a DPP TAR profile practical in the time we have? This decides whether we build it.
10. **Q-P1-10** Does web3.py 8 work with the DCAPv2 ABI for `getChecksum`, or do we pin 7.x?

## Phase 0 gate

| Gate criterion | Status |
|---|---|
| Official requirements understood | ✅ Read in full. Template, submission channel and repository access are still open (Q-01…Q-05). |
| Critical technical unknowns identified | ✅ Q-P1-1…10 |
| Environment blockers documented | ✅ The Docker daemon is not running. |
| Team responsibilities established | ✅ Proposed, with Developer A and B as placeholders until the team confirms names. |
| Critical path established | ✅ [TASK_BOARD.md](../TASK_BOARD.md) |
| Scope achievable relative to the deadline | ⚠️ Only with the MVP cut in ADR-008. The full brief is not achievable by 13 Dec. |
| Research not presented as experimentally verified | ✅ Every Compellio finding is marked "source only, not yet confirmed by experiment". |

**Phase acceptance: PARTIALLY COMPLETE.** The core Phase 0 work is complete. The broad market, standards and competitor research (R-01…R-03) and the open official questions Q-01…Q-05 remain. Neither blocks Phase 1.
