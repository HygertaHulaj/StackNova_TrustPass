# Adoption Plan — TrustPass (REQ-09, 30 % of the score)

**Status:** DRAFT, 2026-12-11. Based on [ESPR_RESEARCH.md](../research/ESPR_RESEARCH.md) (R-01), [COMPETITOR_RESEARCH.md](../research/COMPETITOR_RESEARCH.md) (R-02) and [KOSOVO_MARKET_RESEARCH.md](../research/KOSOVO_MARKET_RESEARCH.md) (R-03).
**Rule:** every fact has a source in those files. Everything we intend to do is marked **PROPOSED**. **No partner, customer or contact exists today.**

The challenge asks: "Is there a real user and buyer, and a way to reach them?"

## 1. One-paragraph answer

Kosovo's wood and furniture sector is growing and export-led: roughly 8,600 employees (8,647 in 2023) and €82 million furniture turnover in 2023, with Germany and Switzerland among the top destinations (R-03). EU buyers are starting to ask suppliers for product data. The EUDR applies to large and medium operators from 30 December 2026, and the Commission's working plan gives furniture an indicative 2028 timeline for ecodesign measures, which come with a Digital Product Passport (R-01). TrustPass lets a Kosovo furniture maker publish a bilingual passport through the Compellio Registry, and lets the foreign buyer **verify it independently**. We plan to reach manufacturers through the Association of Wood Processors of Kosovo (SHPDK/AWPK), which already takes member companies to EU buyer meetings and fairs (R-03 §4).

## 2. Who uses it, who trusts it, who pays

| Role | Who | What they get | Evidence |
|---|---|---|---|
| **User** | Export-oriented furniture manufacturers (solid-wood, kitchen, office furniture), probably the owner or export/quality manager (assumption, to check in the pilot) | Passport created from product data they already have (time per passport is measured in the pilot); QR on the product and catalogue; a credible answer when a buyer asks for product data | Sector size and exports: R-03 §2–3 |
| **Reader (trusts it)** | EU and Swiss importers, retailers and project buyers; later end customers, repairers and recyclers | Origin, composition, care and repair, lifecycle history, and a verification check they can run themselves, not "trust us" | DPP purpose and audiences: R-01 §2 |
| **Buyer (pays)** | The manufacturer (subscription per active product, **PROPOSED**). During the pilot: free | Lower friction in buyer due diligence; a differentiator at fairs | Payer model is a hypothesis, tested in the pilot |
| **Channel** | SHPDK / AWPK | A concrete digital-readiness service for members before EU fairs | Founded 2004; B2B mission to Lausanne with 23 manufacturers (Oct 2026); Stockholm Furniture Fair 2027 call (R-03 §4) |

**Why a Kosovo maker would pay for this instead of a cheaper SaaS tool (R-02):** the listed competitors target EU SMEs in general. None of the pages we read state Albanian support or independent on-chain verification. TrustPass offers both and fits the local sector. We cannot win on price, since the entry tier listed by DPP-Tool is free or a few euros a month. Our case is verifiability and local onboarding.

## 3. Why now

1. **EUDR, 30 Dec 2026** (large/medium) and **30 Jun 2027** (micro/small) (R-01 §3). EU importers will be asking wood suppliers for origin data. TrustPass does **not** do EUDR due diligence; the point is that supplier data requests are becoming routine.
2. **Furniture under the ESPR, indicative 2028** adoption timeline (R-01 §2). It is voluntary now, so early adopters can learn at low cost.
3. **Stockholm Furniture Fair 2027, 9–12 Feb 2027**: SHPDK is recruiting exhibitors now (R-03 §4). A passport QR on the stand is a visible, low-risk first use.

## 4. Go-to-market steps — PROPOSED

| When | Step | Success measure |
|---|---|---|
| After Selection Day (17 Dec 2026) | Contact SHPDK through its public contact page; offer a 20-minute demo of the PoC to the association. No claims of partnership before they agree | A meeting held (yes/no) |
| Jan 2027 | Members-only briefing (online or at SHPDK) on DPP/EUDR basics with the TrustPass demo; ask for **3–5 volunteer manufacturers** | Number of volunteers |
| Jan–Feb 2027 | **Pilot:** each volunteer publishes passports for 2–5 real products; we do the data entry with them; QR labels printed | Passports published and verified; time per passport |
| 9–12 Feb 2027 | Pilot firms that exhibit in Stockholm show the QR to buyers | Buyer scans; verification results recorded |
| Mar 2027 | Interviews with pilot firms and at least 3 of their buyers: is it useful, would they pay, which fields are missing | Willingness to pay; field gaps list |
| Q2 2027 | Decide: continue (move to a public test network, then production), change course, or stop | Go/no-go written up |

Funding (**PROPOSED**): the challenge states that "Compellio and Kutia may promote it to attract pilot funding" (CHALLENGE_REQUIREMENTS §6). We would ask them to support exactly this pilot. We do not name any donor as a funder.

## 5. Path from PoC to pilot (technical)

What exists today runs on a local Anvil chain (see [ARCHITECTURE.md](../ARCHITECTURE.md)). For a pilot that buyers abroad can open:
1. Hosted deployment with HTTPS and a public `PUBLIC_APP_URL`, so QR codes work outside the LAN.
2. Move the Registry to a public **test** network (Etherlink Shadownet, per the official guide) with a new wallet. This is roadmap item OPT-02 and needs approval.
3. Rate-limit public verification (KI-13) and set up backups.
4. Map our schema to the furniture delegated act once it is published.

## 6. Risks

| Risk | Mitigation |
|---|---|
| SHPDK is not interested | Approach exporters directly (the SHPDK public directory, fair exhibitor lists) |
| Manufacturers see no value before the law applies | Pitch the buyer request and fair visibility, not the regulation |
| Cheap EU SaaS tools win on price | Focus on verification and Albanian-language onboarding; test willingness to pay before setting a price |
| ESPR fields differ from our schema | Schema is versioned; passports already keep immutable versions |
| Local chain does not convince foreign buyers | Step 5.2 before buyers rely on it |

## 7. What we do NOT claim

No existing partnership, customer, letter of intent or funding. No EU certification, ESPR or EUDR compliance, or proof of physical authenticity. No market figures beyond those in R-03.
