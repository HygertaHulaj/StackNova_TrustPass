# ADR-003 — Compellio integration: send canonical bytes, verify independently after every write

- **Status:** Proposed. **Must be confirmed by Phase 1 experiments CP-08…CP-13.**
- **Context:** The guide says the checksum is SHA-256(JCS(payload)). The DCAP.Web source hashes the raw request body (C-2). On-chain versions start at 0 (C-3). Failed on-chain updates are swallowed (C-5).
- **Problem:** Making "verified" mean what it says for every published version.
- **Alternatives:** (a) trust the Registry's `checksum` response field; (b) compute our own checksum and compare only with the Registry response; (c) send JCS bytes, then read the chain independently and compare.
- **Decision:** (c). The backend serialises the passport with RFC 8785 (`rfc8785` library), stores those exact bytes, POSTs or PUTs exactly those bytes, checks that the response `checksum` equals ours (case-insensitive), then reads `totalVersions()` and `getChecksum(version-1)` over RPC. Only when all three agree is the version persisted as published.
- **Phase 1 update (2026-12-08, confirmed by experiment, see docs/testing/COMPELLIO_SMOKE_TEST.md):** a PUT while the chain is down returns 201 with a phantom version, and afterwards the API version and the on-chain index **stay offset** (API v4 ↔ on-chain index 2). So we **do not compute** `index = version - 1`. The write protocol is:
  1. Before the write, read `T = totalVersions()` (0 for a new TAR).
  2. Send the JCS bytes and require 201 and `response.checksum == ours` (case-insensitive).
  3. After the write, require `totalVersions() == T + 1` **and** `getChecksum(T) == ours`.
  4. Persist **both** numbers: `registry_version = response.version` and `onchain_index = T`. Public verification reads `getChecksum(onchain_index)` and fetches Registry data with `registry_version`.
  5. If step 3 fails after a 201: the job is FAILED with `REGISTRY_ONCHAIN_DIVERGENCE`. The previous public version stays current. The Registry now holds an unanchored version that is never shown to users.
- **Status after Phase 1:** Accepted.
- **Reason:** Survives every upstream quirk we know of, and implements the guide's verification literally.
- **Trade-offs:** One extra RPC round-trip per publish.
- **Security:** The backend holds **no signing key**. It does read-only RPC; only the Registry signs.
- **Consequences:** The verification statuses VERIFIED, MISMATCH, UNAVAILABLE, NOT_REGISTERED and INVALID_PROOF. The demo never falls back to a mock.
