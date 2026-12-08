# Official Getting Started Guide — Analysis

| Field | Value |
|---|---|
| Source title | *BlockJump Open Innovation Challenges — Getting started (Registry API and BCBCTI)* |
| Source URL | https://kutia.net/wp-content/uploads/2026/11/BlockJump_Getting_Started_Guide_Registry_API_BCBCTI_v1.1.pdf |
| Version | v1.1 (from filename) |
| Pages | 3, all read: p.1 Registry API (all challenges), p.2 BCBCTI (Challenge 3, **out of scope**), p.3 Key concepts |
| Access date | 2026-12-08 |

## Page 1: "Start with the Registry API" (applies to us)

| # | Guide statement | Implication |
|---|---|---|
| G-1 | Every PoC registers its records as **TARs** through the Compellio Registry API, which runs locally with Docker. | Mandatory integration path. |
| G-2 | Architecture: App → JSON record → Registry API (keeps JSON off-chain) → anchoring → Blockchain (**one smart contract per record**). | Each passport gets its own contract. |
| G-3 | **Anchoring = canonicalise, hash, deploy.** TAR ID format `urn:tar:eip155.<chain>:<contract>`. | |
| G-4 | Step 1: no clone needed. Images come from ghcr.io. "On Windows, use Git Bash." Save `docker-compose.yml` from the README. | |
| G-5 | Step 2: `docker compose up -d`. API **localhost:8080**, Swagger **localhost:8080/swagger**, chain **:8545**. | **Conflicts with the upstream compose file, which maps 6060→8080.** See C-1. |
| G-6 | Step 3: `POST /api/v1/TAR` with any JSON. Returns **201** with `id`, `version`, `checksum`, `data`. | The actual response also has `receipt` and `_sdHashes`. See C-4. |
| G-7 | Step 4: `GET /api/v1/TAR/{id}` returns the latest version. `PUT /api/v1/TAR/{id}` creates a new version. `GET /api/v1/TAR/version/{id}:1` returns version 1. | |
| G-8 | Step 5 Verify: `SHA-256(JCS(payload)) = getChecksum(version)`. "The contract address ends the id." | Version indexing and hash input need checking. See C-2 and C-3. |
| G-9 | Step 6 (optional): live network via `DCAP__PrivateKey`, `DCAP__BlockchainUrl` (`https://node.shadownet.etherlink.com`), `DCAP__BlockchainId` (`127823`). | Optional; P2 for us. |
| G-10 | **TAR Profiles**: any JSON is accepted, but in the Compellio model a record points to a profile through `@context`. Start from "Data initialization" in the README. | P1: one DPP profile TAR, created per environment. |
| G-11 | "Contract deployment failed" means the Registry cannot reach the chain, or the wallet has no funds. | Error to handle. |
| G-12 | **Register one TAR at a time: parallel registrations are not supported.** | Serialise all writes (ADR-006). |

## Page 2: BCBCTI (Challenge 3): out of scope

We do **not** implement BCBCTI, STIX or TAXII. One useful detail: page 2 runs the Registry on **:6060** and says "No authentication: keep it private." The Registry has no authentication, which the source code confirms.

## Page 3: Key concepts

- Smart contract: "The Registry deploys one for each TAR; it holds the checksum of every version."
- TAR = contract + its JSON. In `urn:tar:eip155.31337:5fbd…`, 31337 is the chain ID and the last part is the contract address. **The example shows no `0x` prefix** (C-6).
- TAR Profile = a TAR that describes a record type. Records point to it in `@context`.
- Live-network safety: use a new wallet, keep keys out of the repo, and treat the example compose key as public. Faucet: shadownet.faucet.etherlink.com. Explorer: shadownet.explorer.etherlink.com.

## Guide vs. upstream implementation

Full evidence is in [COMPELLIO_RESEARCH.md](COMPELLIO_RESEARCH.md#contradictions).

| ID | Guide | Upstream code (DCAP.Web @ `341ddd7`) | Phase 1 action |
|---|---|---|---|
| C-1 | API on `localhost:8080` | `docker-compose.yml` maps host **6060** → container 8080 | Use 6060 on the host, as upstream does. Document both. |
| C-2 | Checksum = `SHA-256(JCS(payload))` | Registry hashes `JsonElement.ToString()` of the **request body as sent**, with no JCS step | Send JCS-canonical bytes as the request body, so both formulas give the same value. Prove it in an experiment. |
| C-3 | `getChecksum(version)`, with versions starting at 1 in the API | Contract versions start at **0** (`_nextVersionId++` starting at 0). API version N maps to on-chain `getChecksum(N-1)`. | Prove it in an experiment. |
| C-4 | 201 response: `id, version, checksum, data` | Also `receipt` (UUID) and `_sdHashes` (null). `checksum` is `0x` plus **uppercase** hex. | Normalise case when comparing. |
| C-5 | "An update adds a new version" | `PUT` returns **201**. If the on-chain `push` fails, the exception is **swallowed**, but the new version is still written to the Registry index. | Verify on-chain after **every** write (ADR-003). |
| C-6 | TAR ID without `0x` | The code builds the ID from Nethereum `receipt.ContractAddress`, which probably includes `0x`. The update path accepts both. | Record the actual format. |
| C-7 | "Every earlier version stays readable" | True for the file-based index (append-only CSV plus JSON files on a volume) | Test persistence. |
