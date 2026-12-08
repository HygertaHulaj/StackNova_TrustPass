# Identifier Strategy

| Identifier | Format | Scope | Stability |
|---|---|---|---|
| `passportId` (public ID) | `TP-` + 10 Crockford base32 characters (no I, L, O, U), random, for example `TP-7Q2M9X4K1D` | Global within a TrustPass deployment | **Permanent.** It is printed in the QR code and never reused. Random, so it reveals nothing about volumes. |
| QR URL | `{PUBLIC_APP_URL}/p/{passportId}` | — | Permanent. It never contains a version, token or TAR ID, so the same QR code keeps working after updates (the brief's §55 rule). |
| TAR ID | `urn:tar:eip155.<chainId>:0x<address>` | **Per environment** (ADR-010) | One per passport, for every version. Stored, never hardcoded. |
| `registry_version` | Integer assigned by the Registry | per TAR | It can run ahead of the on-chain count after a failed write (KI-07). |
| `onchain_index` | 0-based index in the DCAPv2 contract | per TAR | Stored per published version and used for verification. |
| `passportVersion` | TrustPass version, 1, 2, … | per passport | Only successful, verified publications get a number. |
| `publicationId` | UUID v4 of the publication job | per attempt | Put in the payload so `/TAR/find` can find an ambiguous write. |
| `sku` | Manufacturer text | unique per organisation | |
| `gtin` | Optional, 8/12/13/14 digits | GS1 | Stored, not resolved. A GS1 Digital Link resolver is P2. |
| `batchNumber` / `serialNumber` | Manufacturer text | per product | |

## Kosovo country code policy

`XK` is **not** an officially assigned ISO 3166-1 alpha-2 code. It is a *user-assigned* code that the European Commission, several international organisations and many software systems use for Kosovo. TrustPass uses `XK` in `originCountry` and `countryCode` fields because no assigned ISO code exists. The UI displays the name "Kosovo" / "Kosova", and the documentation states this policy. We do not present `XK` as an ISO-assigned code.
