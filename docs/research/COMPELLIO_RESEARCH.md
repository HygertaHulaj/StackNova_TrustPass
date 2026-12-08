# Compellio Registry — Source-Code Research

**Status:** static source review only. **No experiment has been run yet**, because the Docker daemon was not running during Phase 0 (see [ENVIRONMENT_AUDIT.md](../ENVIRONMENT_AUDIT.md)). Every behaviour below is a finding from reading the code. Phase 1 must confirm each one by experiment.

## Sources inspected (access date 2026-12-08)

| Repository | Commit | Commit date | Licence |
|---|---|---|---|
| https://github.com/compellio/DCAP.Web | `341ddd7a9b171c89b0411ce63199cb0b41623379` | 2026-12-01 | GPL-3.0 |
| https://github.com/compellio/dcap-token-smart-contract | `aad3c02242977dcd22d7e9a3632473fa81e58773` | 2025-07-01 | see repo `LICENSE` |
| https://github.com/compellio/dcap-asset-explorer | `02bebaa65129338f59dc2b3f29464188606c0636` | 2025-06-24 | see repo `LICENSE` |

Container tags published on ghcr.io (anonymous registry API, 2026-12-08):

- `ghcr.io/compellio/dcap-web`: `latest`, `v0.0.2` … `v0.0.9`. The newest semver tag is **v0.0.9**.
- `ghcr.io/foundry-rs/foundry:stable`: the manifest exists (HTTP 200).

Files reviewed: `docker-compose.yml`, `Dockerfile`, `Program.cs`, `appsettings.json`, `RestApi/Controllers/V1/TARController.cs`, `TARReceiptController.cs`, `RestApi/Models/V1/TAR.cs`, `Contracts/TARContract.cs` (it embeds the full Solidity source of **DCAPv2 / TAR / ITAR**), `Contracts/ContractDefinition/DCAPv2Definition.cs`, `README.md`, and `.github/workflows/publish-containers.yml`.

## Answers to the 33 research questions

**V** = verified from source. **E** = needs an experiment in Phase 1. **O** = open.

| # | Question | Finding | Status |
|---|---|---|---|
| 1 | What is a TAR? | A deployed **DCAPv2** contract (one per record) that holds one `bytes32` checksum per version, plus the JSON stored off-chain by the Registry. | V |
| 2 | How is the ID generated? | `$"urn:tar:eip155.{ChainId}:{contractResponse.ContractAddress}"` in `TAR.AddOrUpdateAsync`. Whether the address is prefixed with `0x` and its letter case are unknown. | V / E (format) |
| 3 | How is the ID parsed? | Update path: `tarId.Split(':')`. If segment 2 starts with `eip`, it takes the last segment as the address and adds `0x` if it is missing. Our parser should do the same: `urn:tar:eip155.<chainId>:<address>`. | V |
| 4 | How is JSON registered? | `POST /api/v1/TAR` with any JSON body, bound as `JsonDocument`. | V |
| 5 | How is JSON stored off-chain? | Each version is written to `{StoragePath}{receipt}.json` (default `/data/`). The index is an append-only CSV `TARReceipts.csv` with columns `id;receipt;checksum;version`. | V |
| 6 | How is the checksum stored on-chain? | `SHA256(UTF8(JsonElement.ToString()))` → 32 bytes → `bytes32` passed to the constructor (v1) or to `push` (later versions). | V |
| 7 | How are contracts deployed? | Nethereum deploys `DCAPv2(uriPrefix, checksum, predecessorId="")`, signed with `DCAP__PrivateKey`. The transaction type is **legacy**. | V |
| 8 | How do updates work? | `PUT /api/v1/TAR/{id}` calls `push(checksum)` on the existing contract and appends a CSV row with `version = count(rows with id) + 1`. | V |
| 9 | How are historical versions retrieved? | `GET /api/v1/TAR/version/{id}:{n}`, plus `/version/raw/…` and `/version/canonicalized/…`. **The "canonicalized" endpoint returns the same raw text and does no canonicalisation.** | V |
| 10 | Which endpoints exist? | See [API_REFERENCE.md](../compellio/API_REFERENCE.md). | V |
| 11 | Which status codes? | 201 on POST and PUT. 200 on GET. 404 when the record is missing. 400 for bad version syntax (enum body). 204 on DELETE, which is a **no-op**. Unhandled exceptions, for example a failed deploy, probably give 500. | V / E (500) |
| 12 | Which response fields? | `id`, `receipt`, `data`, `checksum`, `version`, `_sdHashes` (README examples). | V / E |
| 13 | Is registration idempotent? | **No.** Every POST deploys a new contract. There is no idempotency key. | V |
| 14 | Can records be listed or searched? | `POST /api/v1/TAR/find` with `{"any":"substring"}`. It returns TARs whose raw JSON contains **any** of the values, and 404 when nothing matches. Lookup by receipt is `GET /api/v1/TAR/receipt/{uuid}`. | V |
| 15 | Are concurrent writes supported? | **No.** The CSV index is read, modified and rewritten with no lock, and the guide says the same. | V |
| 16 | How do we recover from a failed or ambiguous write? | A POST that fails after the JSON file is written leaves an orphan file and no index row. After a timeout we can search with `POST /find` for a unique nonce in our payload (`passportId` plus job ID) to find out whether the TAR was created. | V / E |
| 17 | How does JSON canonicalisation work? | **The Registry does not canonicalise.** `JsonElement.ToString()` returns the **raw text of the request body** as parsed. Only the token range of the root element is kept, so whitespace inside the JSON is preserved. | V (code) / E |
| 18 | Which exact payload is hashed? | The raw request body text of the root element, in UTF-8. | V / E |
| 19 | Which hash algorithm? | SHA-256. | V |
| 20 | How are checksums represented? | API: `"0x" + uppercase hex`. On-chain: `bytes32`. The `Updated` event carries a lowercase hex string. | V |
| 21 | How is the contract address extracted? | It is the last `:` segment of the TAR ID. | V |
| 22 | Which ABI? | **DCAPv2** (TAR plus ITransferableTAR), Solidity `^0.8.24`. The ABI is documented in [SMART_CONTRACTS.md](../compellio/SMART_CONTRACTS.md). The older `dcap-token-smart-contract` repo has a **different, string-based** ABI (`checksum(uint256) returns string`). **Do not use it.** | V |
| 23 | How do we read the checksum of a specific version? | `getChecksum(uint256) returns (bytes32)`. **On-chain versions start at 0, so API version N maps to `getChecksum(N-1)`.** It reverts with `"TAR: version does not exist"` for a version that does not exist. `totalVersions()` returns the number of versions. | V / E |
| 24 | How do TAR profiles work? | A profile is an ordinary TAR whose JSON is a JSON-LD context. The README describes this chain: root asset schema TAR, then a profile TAR whose `@context` array starts with the root TAR ID, then records whose `@context` is the profile TAR ID. | V |
| 25 | How does `@context` reference a profile? | It holds a string TAR URN, or an array of a URN plus an inline context object. | V |
| 26 | How does URI resolution work? | `dataUri(uint256)` returns `uriPrefix + contractAddress` (lowercase hex with `0x`), the same for every version. Nothing resolves it automatically; `DCAP__UriPrefix` is just a string. | V |
| 27 | How does Registry data persist? | The `registry-data` volume is mounted at `/data`. | V / E |
| 28 | How does blockchain state persist? | Anvil runs with `--state /state/anvil.json --preserve-historical-states` on the `anvil-state` volume. Anvil writes the state on shutdown, which is why `stop_grace_period: 30s`. **A hard kill may lose state.** | V / E |
| 29 | Authentication and authorisation? | **None.** The API-key code is commented out. CORS allows any origin in Development. | V |
| 30 | How should the Registry be secured? | Never expose it publicly. Keep it on an internal Docker network; only our backend calls it. | Decision |
| 31 | Which Docker images? | `ghcr.io/compellio/dcap-web` (latest or v0.0.9), `ghcr.io/foundry-rs/foundry:stable` with the `anvil` entrypoint, `otterscan/otterscan:latest` (optional). | V |
| 32 | Which ports and environment variables? | Registry container port 8080 (`6060:8080` upstream). Anvil 8545. Otterscan 80 (`5100:80`). Variables: `DCAP__PrivateKey`, `DCAP__BlockchainUrl`, `DCAP__BlockchainId`, `DCAP__UriPrefix`, `DCAP__StoragePath` (default `/data/`), `ASPNETCORE_ENVIRONMENT` (**Swagger is only served when this is `Development`**). | V |
| 33 | Licensing? | DCAP.Web: GPL-3.0. Contracts: GPL-3.0-or-later. We call the Registry over HTTP as a separate program and do not copy its code, so **[interpretation, not legal advice]** our code is not a derivative work. If we vendor the ABI JSON, we attribute it. | V / O |

## Contradictions

| ID | Topic | Evidence | Risk | Mitigation |
|---|---|---|---|---|
| C-1 | Port | Guide: `localhost:8080`. Compose: `6060:8080`. README: default 8080. | Low | Use host port 6060 and container port 8080. Make both configurable. |
| C-2 | **Hash input** | Guide: `SHA-256(JCS(payload))`. Code: SHA-256 of the raw request text. | **High.** If we send pretty-printed or non-canonical JSON, the guide's verification fails even though nothing was tampered with. | **The backend serialises the payload with RFC 8785 JCS and sends exactly those bytes** (`Content-Type: application/json; charset=utf-8`). Then raw = JCS and both formulas agree. An experiment must confirm that ASP.NET does not re-encode the body. |
| C-3 | **Version indexing** | API versions start at 1. Contract versions start at 0. | **High.** Off-by-one gives a false "mismatch" or a revert. | `onchain_index = api_version - 1`. Cover it with a test. |
| C-4 | Response fields | Guide lists 4 fields. The code returns 6. | Low | Make the Pydantic model accept extra fields. |
| C-5 | **Silent on-chain failure on update** | `SetNewChecksum` catches every exception and returns `ex.ToString()` as the "transaction hash". The caller ignores it and still appends version N+1 to the CSV. | **High.** The Registry can report a version that is not on-chain. | After every PUT: check `totalVersions()` equals the API version and that `getChecksum(v-1)` equals our checksum. Otherwise mark the job **FAILED/UNKNOWN**. |
| C-6 | TAR ID address format | The guide example has no `0x`. The code uses Nethereum's address, which is probably `0x`-prefixed and lowercase. | Medium | Normalise on parse. Record the real value. |
| C-7 | Response `data` encoding | `data` is re-serialised by System.Text.Json, whose default encoder **escapes non-ASCII**, so `ë` becomes `ë`. | Medium | Never hash response bytes. Parse the JSON, apply JCS, then hash. Our own stored canonical bytes are the reference. |
| C-8 | Contract repos | `dcap-token-smart-contract` (DCAPToken, string checksums, `checksum()` and `total()`) differs from the DCAPv2 that the Registry deploys (bytes32, `getChecksum()` and `totalVersions()`). | Medium | Use the DCAPv2 ABI only. |
| C-9 | Chain in README | README examples use chain 128123 (old Etherlink testnet). The guide uses Shadownet 127823. The code auto-verifies on an explorer only when the chain is 128123. | Low | Use local 31337. Testnet is optional. |
| C-10 | DELETE | Documented as "archive", but `ArchiveAsync` is a no-op. | Low | Never rely on it. Revocation is a new version with `status: REVOKED`. |
| C-11 | Image tag | Compose uses `:latest`. | Medium | Pin `v0.0.9` (or a digest) after Phase 1 confirms it behaves the same. |

## Other observations

- `POST /api/v1/TAR` blanks the `id` if it contains "compellio". This is irrelevant for local chains.
- `GET /api/v1/TAR/{id}` re-reads **all** JSON files on every call: O(N) disk reads. This is fine for a PoC.
- `UseHttpsRedirection` is on, but no HTTPS port is configured, so plain HTTP works on the internal network. Confirm in Phase 1.
- `ClientBase.ConnectionTimeout = 5 min` and `Thread.Sleep(2000)` twice during deploy, so **a POST takes at least about 4 seconds**. Our HTTP client timeout must be larger, for example 120 s. Publication must run as a background job, not inside a user request.
- The JWT settings in `appsettings.json` are unused.

## Upstream compose (commit `341ddd7`), for reference

```yaml
registry-api: image ghcr.io/compellio/dcap-web:latest, ports 6060:8080,
  env DCAP__PrivateKey=<anvil account #0 public dev key>, DCAP__BlockchainUrl=http://ethereum:8545/,
  DCAP__BlockchainId=31337, DCAP__UriPrefix=https://registry.example.com/, ASPNETCORE_ENVIRONMENT=Development,
  volume registry-data:/data
ethereum: ghcr.io/foundry-rs/foundry:stable, entrypoint anvil,
  --host 0.0.0.0 --state /state/anvil.json --preserve-historical-states, stop_grace_period 30s, user root,
  ports 8545:8545, volume anvil-state:/state
explorer: otterscan/otterscan:latest, ports 5100:80, ERIGON_URL=http://127.0.0.1:8545
```
