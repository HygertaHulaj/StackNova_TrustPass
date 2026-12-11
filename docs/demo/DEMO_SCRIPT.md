# Demo video script: TrustPass (2 minutes)

**Status:** DRAFT, 2026-12-11 (T-S07). Not recorded yet.
**Submission rule (SUB-3):** a 2-minute video showing the working PoC. Judging is 70 % "does it work, use the Registry API properly and match the report", 30 % adoption. So the video spends most of its time on the Registry and blockchain proof, and closes with the adoption plan.
**Data:** the ORG-DEMO-03 dataset from `app.scripts.demo_showcase` (docs/database/SEED_DATA.md). Passport IDs below are those of the current demo stack; a fresh stack gets new ones.
**Honesty rules for the voice-over:** "verified" means *unchanged since the manufacturer published it*, never "genuine" or "certified". Everything shown is synthetic demo data on a local test chain (Anvil, chain 31337). No partner is named as a partner.

## Story in one line
A buyer scans a Kosovo-made table and checks it on the blockchain themself → we try to cheat and fail → the manufacturer publishes a new passport live through the Compellio Registry → versions and revocation → plan to reach real manufacturers.

## Shot list and voice-over (≈ 250 words: about 1:40 of speech at 150 words a minute, leaving room for pauses)

| Time | Screen (what to do) | Voice-over |
|---|---|---|
| **0:00–0:10** | **Phone**: scan the QR label of the oak dining table (print it from *QR codes*, or show it on a second screen). The public page opens: `/p/TP-AW62GJEGR1`. | "This oak table was made in Kosovo. The buyer scans the QR code on it: no app, no account." |
| **0:10–0:32** | **Desktop**, same page at 1280 px. Let the four verification steps tick. Scroll to the two fingerprints and the "=" line. Open **Technical details**: TAR ID, contract, on-chain index. | "The page doesn't ask anyone to trust us. It takes version 2 of this passport, calculates its SHA-256 fingerprint over the RFC 8785 canonical form, and reads the fingerprint the Compellio Registry anchored for this passport. It calls `getChecksum` on the passport's own contract. They are identical, so nothing has changed since the manufacturer published it." |
| **0:32–0:45** | *Try it: change the data* → **Open the test** → **Change one material share** → **Check my copy**. Red result; the differing characters are marked. | "Now let's cheat: change one material share and check the copy. The fingerprint no longer matches, and the check fails." |
| **0:45–1:15** | Sign in as `demo@demo-furniture.example` (sign in **before** recording and start from the dashboard). Dashboard: point at *Not published yet: 1* and *Certificates expiring: 1*. **Products → Oak coffee table (demo)** → the step tabs show green ticks → **Review** → **Publish passport** → confirm. The three progress steps run (~5 s). Click **Open public page** → "Verified on the blockchain". | "The manufacturer's side. The dashboard shows what is published, and a certificate that expires soon. This coffee table is a complete draft, all five steps done. Publish. TrustPass freezes the draft and registers it with the Compellio Registry. Then it checks the blockchain itself, and only a confirmed version goes public. A few seconds later, the new passport is live and verified." |
| **1:15–1:35** | Back to the oak table's public page, scroll to **Product journey**: v1, *Inspected*, v2. Then open the revoked bed: `/p/TP-D7M0M9QPG6` (red badge "Revoked · record verified"). | "Passports change over time. After an inspection the table got version 2: same Registry record, new anchored version, and version 1 can still be checked. If a product is withdrawn, the revocation is anchored as a new version, so the history stays intact." |
| **1:35–1:45** | **Terminal** (pre-typed, see below): `cast call … getChecksum(uint256)(bytes32) 1` prints `0x0eb3a23f…86811ea`. Place it beside the fingerprint on the page. | "No mock: we read the chain directly, and it returns the same fingerprint." |
| **1:45–2:00** | Closing card: logo, "TrustPass: passports anyone can verify", 3 bullets: *Pilot: 3–5 Kosovo furniture makers · Before Stockholm Furniture Fair, Feb 2027 · Albanian + English*. | "Kosovo's furniture makers export to Germany and Switzerland, and EU buyers are starting to ask for product data. Next we plan a free pilot with three to five manufacturers before the Stockholm Furniture Fair. TrustPass: passports anyone can verify." |

The closing facts come from docs/business/ADOPTION_PLAN.md. The pilot is **planned**, not agreed, so say "we plan".

## Terminal shot (1:35)
Prepare this in a terminal with a large font before recording. The command reads version 2 (on-chain index 1) of the oak table straight from the local chain:

```powershell
docker compose exec ethereum cast call 0x7a2088a1bfc9d81c55368ae168c2c02570cb814f "getChecksum(uint256)(bytes32)" 1 --rpc-url http://127.0.0.1:8545
```

Expected output (checked 2026-12-11): `0x0eb3a23ff029612391a54274d2ba5a183ed414b52539628045b5cb39386811ea`, which is the "Fingerprint stored on the blockchain" on `/p/TP-AW62GJEGR1`.

## Before recording (checklist)
- [ ] Stack up: `docker compose ps` shows all services running; http://localhost:8080 loads. Hard refresh (Ctrl+F5).
- [ ] Browser: a clean profile or guest window, bookmarks bar hidden, zoom 110 %, window 1280×720 or 1920×1080, English UI. Optional: switch to **Shqip** for 2 seconds in scene 4 to show the bilingual UI.
- [ ] Windows: "Show animations" **on** (Settings → Accessibility → Visual effects); otherwise the verification steps appear at once with no animation.
- [ ] Signed in as `demo@demo-furniture.example` in the desktop browser before scene 4 (the password is `SEED_DEMO_PASSWORD` in `.env`; never show it on screen).
- [ ] Phone on the same Wi-Fi; the QR codes point to `http://192.168.1.7:8080` (`DEMO_PUBLIC_APP_URL`). Test one scan first.
- [ ] The oak coffee table is still **unpublished** (Dashboard: "Not published yet: 1").
- [ ] Notifications off (Focus assist), no other tabs, mouse highlighting on in the recorder if available.
- [ ] Record the scenes separately and cut them together; aim for 1:55 so it never exceeds 2:00.

## Retakes
Publishing is permanent (the Registry and chain cannot be undone), so the coffee table can be published live only once. For another take of scene 4, use one of these:
- **Update instead of create:** open *Walnut lounge chair (demo)*, add a lifecycle event in Review (for example *Maintained*), then **Publish version 2**. Change the voice-over to "publishes version 2".
- **A fresh draft:** in *Products → New product*, copy the coffee table's data under a new SKU. This takes about 3 minutes, so do it before recording.

Do not re-run `demo_showcase` to get a new coffee table: it skips SKUs that already exist.

## What the video must not claim
- That the product is genuine, certified, or EU/ESPR-compliant. A match proves only that the data hasn't changed since publication.
- That SHPDK/AWPK or any manufacturer is a partner.
- That this runs on a public network. It is a local test chain (Anvil 31337), and the page says so.
