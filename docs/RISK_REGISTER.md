# Risk Register

| ID | Risk | Prob. | Impact | Mitigation | Owner | Status |
|---|---|---|---|---|---|---|
| RK-01 | **Deadline (5.5 days) versus the size of the brief** | High | Critical | MVP cut (ADR-008), day plan, feature freeze Sat 12:00, submit by Sun 18:00 | AB | Open |
| RK-02 | Registry hashes raw bytes, not JCS (C-2), so verification fails for valid data | High | High | Send JCS bytes; test CP-09/CP-10 | A | **Mitigated** (confirmed and handled in `anchoring.py`) |
| RK-03 | Off-by-one between API version and on-chain index (C-3) | High | High | Store the real `onchain_index` per version (drift reproduced, KI-07) | A | **Mitigated** |
| RK-04 | Registry reports an update as successful when the on-chain push failed (C-5) | Medium | High | Verify on-chain after every write; job FAILED/UNKNOWN; no automatic retry | A | **Mitigated in adapter** (reproduced; unit-tested). Worker still to build. |
| RK-05 | Anvil state lost on a hard kill or wiped volume, leaving orphaned TAR references in the DB | Medium | High | Graceful stop (`stop_grace_period`); never run `down -v`; persistence test; demo-day reset script that re-seeds consistently | A | Open |
| RK-06 | Parallel registrations corrupt the CSV index | Medium (if not handled) | High | One worker plus a PostgreSQL advisory lock | A | Open: **reproduced (an index entry was lost)** |
| RK-07 | Ambiguous write (timeout after the Registry deployed the contract) creates a duplicate TAR | Low | Medium | Job set to UNKNOWN; reconcile with `/TAR/find` on a nonce in the payload; manual runbook | A | Open |
| RK-08 | Docker Desktop not running or unstable on the Windows machines | Medium | High | Start it now; Developer B audits their machine on day 1 | AB | Resolved on A's machine; B still to audit |
| RK-09 | Frontend and backend contract drift | Medium | Medium | OpenAPI frozen Wed 18:00; generated TS types; review contract changes | AB | Open |
| RK-10 | New major versions (web3 8, TS 7, Vite 8, Pinia 4) have breaking changes or immature tooling | Medium | Medium | Pin; fall back to the previous major version on the first sign of trouble | AB | Mostly resolved: web3 8 works; TS 6 used (not 7); openapi-typescript via npx |
| RK-11 | Report template, submission channel or repository-access requirements unknown | Medium | Critical | Ask the support channel **today** (Q-01…Q-05) | AB | Open |
| RK-12 | Overclaiming (EU compliance, authenticity) costs points under "match the report" | Medium | Medium | Trust-limitations section; claims checklist in the final audit | AB | Open |
| RK-13 | QR scan from a phone fails because the encoded URL is localhost | High | Medium | `PUBLIC_APP_URL` = LAN IP or tunnel for the demo; test MOB-01 | B | Open |
| RK-14 | Leaking a private key (the Anvil key is public, but a testnet key would not be) | Low | High | `.env` git-ignored; key only in the Registry container; no testnet without approval | A | Open |
| RK-15 | The Registry has no authentication; an exposed port lets anyone write TARs | Medium | Medium | Do not publish its port in the integrated compose; localhost only in dev | A | Open |
| RK-16 | Adoption section is weak because of no real manufacturer contact | Medium | Medium (30 %) | Sourced market research; a pilot proposal labelled as proposed; contact only with team authorisation | AB | Open |
