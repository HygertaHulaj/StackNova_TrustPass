# Compellio Smart Contracts — DCAPv2 (deployed by the Registry)

Source: the Solidity source embedded in `DCAP.Web/Contracts/TARContract.cs` (commit `341ddd7`). Licence GPL-3.0-or-later, © 2025 Compellio S.A. The Registry deploys **DCAPv2**, which extends **TAR** (implements `ITAR`) and implements `ITransferableTAR`. The compiler version used for explorer verification is `v0.8.28`, with EVM version `paris`.

> ⚠️ `github.com/compellio/dcap-token-smart-contract` contains an **older, different** contract (`DCAPToken`: `checksum(uint256) returns (string)`, `total()`, `push(string)`). The Registry does not deploy it. **Do not use its ABI.**

## Read functions we use (minimal ABI)

```solidity
function getChecksum(uint256 version) external view returns (bytes32); // reverts "TAR: version does not exist"
function totalVersions() external view returns (uint256);
function hasVersion(uint256 version) external view returns (bool);
function hasChecksum(bytes32 checksum) external view returns (bool);
function getVersion(bytes32 checksum) external view returns (uint256); // reverts "TAR: checksum not found"
function dataUri(uint256) external view returns (string memory);       // uriPrefix + lowercase address
function owner() external view returns (address);
function isTransferred() external view returns (bool);
function successor() external view returns (string memory);
function predecessor() external view returns (string memory);
function supportsInterface(bytes4) external view returns (bool);
```

Write functions are called only by the Registry, using its key: the constructor `(string uriPrefix_, bytes32 checksum_, string predecessorId_)`, `push(bytes32)` (`onlyOwner`), and `replace(string)` (`onlyOwner`, which freezes the TAR).

Event: `Updated(uint256 indexed version, string checksum)`, where the checksum is lowercase `0x` hex.

## Version indexing (important)

```text
constructor → push(checksum_) → version 0
PUT update  → push(checksum)  → version 1, 2, …
Registry API version N  ⇔  on-chain getChecksum(N - 1)
```

**Verified 2026-12-08 (CP-08):** v1 → index 0, v2 → index 1, `getChecksum(2)` reverts. **However, after a silent update failure (KI-02) the API version and the on-chain index stay offset (CP-13c). TrustPass therefore stores the actual `onchain_index` per version (ADR-003).**

## Independent verification algorithm (planned)

1. Parse `urn:tar:eip155.<chainId>:<address>`. Require `chainId == BLOCKCHAIN_CHAIN_ID` and `eth_chainId` of the RPC to match. Otherwise return **INVALID_PROOF** (wrong network).
2. Run `eth_getCode(address)`. If it is empty, return **NOT_REGISTERED**.
3. Call `totalVersions()`. If it is less than N, return **NOT_REGISTERED** for that version. This covers C-5, the silent push failure.
4. Read `onchain = getChecksum(onchain_index)`, using the index stored at publish time.
5. Compute `local = SHA-256(JCS(published_payload))`. Our stored canonical bytes must hash to the same value.
6. Compare both as lowercase hex. Equal gives **VERIFIED**, different gives **MISMATCH**.
7. An RPC timeout or connection error gives **UNAVAILABLE**. It never counts as a mismatch.

The minimal read ABI, written from the upstream Solidity source and exercised against a deployed contract in CP-08, is at `backend/app/integrations/compellio/contracts/DCAPv2.abi.json`, with attribution. **Selector check (2026-12-08):** all 11 function selectors computed from this ABI (for example `getChecksum(uint256)` = `0x4c9c2757`, `totalVersions()` = `0x0644f83a`) are present in the deployed runtime bytecode (`cast selectors $(cast code <addr>)`).
