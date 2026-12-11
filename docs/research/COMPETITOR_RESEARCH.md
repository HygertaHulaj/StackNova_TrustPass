# R-02 — DPP competitors and TrustPass differentiators

**Accessed:** 2026-12-11. **Time-box:** 2 h. Only what the pages say is recorded. "Not stated" means the page does not mention it, not that the product lacks it.

| Vendor | Source read | Target | Furniture | On-chain anchoring / independent verification | Price stated | Albanian / Kosovo |
|---|---|---|---|---|---|---|
| DPP-Tool | https://dpp-tool.com/en/guide/dpp-software-comparison/ (vendor-written comparison) | "SMEs, startups, pilot projects" | Not named for itself ("every ESPR category") | Not stated; claims versions "sealed in a SHA-256 integrity chain" (a hash chain, not a public ledger) | "Free plan (5 products), then from €7/month (Micro)" | Not stated |
| Traceable (Traceable Digital) | https://circulareconomy.europa.eu/platform/fr/node/9847 ; https://traceable.digital/industries/furniture/ | EU SME manufacturers | Yes: templates "for batteries, textiles, electronics and furniture" | Not stated; has a "verifiers (validation)" role | "pay-as-you-go"; no figure | Not stated |
| TracePass | https://circulareconomy.europa.eu/platform/fr/node/10046 | EU SMEs | Yes, among its category templates | Not stated; "A human reviews and approves every value before the passport is published" | Not stated | Not stated (bg, en, de, it content) |
| Tappr | Listed in the DPP-Tool comparison only | — | Listed with furniture | Not checked | Not checked | Not checked |

**Not read:** WIARA and dpp.cloud (Capterra returned HTTP 403). They are named in search listings as DPP vendors that cover furniture; no claims are made about them.

**Compellio** (https://compellio.com): describes its registry as "Synchronised on/off-chain state … registry integration, and lifecycle traceability". TrustPass is built on the Compellio Registry API, so Compellio is the platform, not a competitor.

## Differentiators we can claim (each one is shown in the demo)

1. **Independent buyer verification.** The buyer's page recomputes `SHA-256(JCS(payload))` and compares it with `getChecksum` read from the chain. None of the pages above state this kind of check.
2. **Version history that stays verifiable.** Every earlier version can still be verified after an update.
3. **Albanian and English** for both the manufacturer UI and the public passport. None of the pages above state Albanian support.
4. **Built for Kosovo furniture makers:** origin, composition in percent, repair and recycling instructions, lifecycle events (e.g. REPAIRED).

## Honest weaknesses (must also be in the report)

- PoC on a **local Anvil chain**, not a public network. "On-chain" currently means a chain we run ourselves. A public test network (Etherlink Shadownet) is roadmap only.
- No furniture delegated-act data set exists yet, so nobody, including us, can map to final ESPR fields.
- Competitors are SaaS products with templates for many categories. TrustPass is a two-person PoC.
- Price benchmark: the entry tier listed by DPP-Tool is free or a few euros a month. TrustPass cannot compete on price for plain DPP hosting; it competes on verifiability and local fit.
