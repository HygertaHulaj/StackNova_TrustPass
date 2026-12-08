# UI audit and quality pass (T-B05)

**Date:** 2026-12-08. **Performed by:** Developer B role (AI-assisted session). **Scope:** every screen of the competition journey, sq + en, 320–1280 px, WCAG 2.2 AA subset. No backend, migration or Compellio code was changed.

**Method**
- Scripted layout audit: each page loaded in same-origin frames at 320, 375, 390, 430, 768, 1024 and 1280 px (Vite dev). It checks for horizontal overflow, interactive targets under 24×24 CSS px (WCAG 2.5.8), unlabeled controls and images without `alt`.
- Manual review of screenshots at 320, 375 and 768 px.
- Contrast computed with the WCAG relative-luminance formula.
- Playwright E2E against the real integrated stack, `compose.yaml` on :8080 ([TEST_RESULTS](../testing/TEST_RESULTS.md)).
- Albanian copy reviewed string by string.

Sources: WCAG 2.2 quick reference (w3.org/WAI/WCAG22/quickref) for 1.4.3, 1.4.10, 1.4.11, 2.4.7, 2.5.8, 4.1.3; playwright.dev (intro, configuration, best practices, emulation).

## Findings

| ID | Severity | Screen | Finding | Reproduction | Proposed fix | Resolution | Test result |
|---|---|---|---|---|---|---|---|
| F-01 | Medium | App layout (products, dashboard) | Content wider than the viewport at 768 px: the whole page scrolled sideways | 768 px → /app/products: `scrollWidth` 809 > 768 | `min-w-0` on the flex content column | Done (`AppLayout.vue`) | Audit 0 overflow; E2E reflow 768 PASS |
| F-02 | Medium | Header, editor, catalogue, publish panel, public page, events | Targets under 24 px high: Sign in (20), ← Products (19), View (20), PNG/SVG (20), v2 ↗ (19), technical-details summary (20), event Remove (text-xs) | audit at any width | `tp-link` utility (min 24 px), `min-h-8` on header/back links and summary | Done | Audit: 0 targets < 24 px at 320/375/768/1024 |
| F-03 | Medium | Success messages, VERIFIED card, readiness | Green text on its 10 % tint: **4.35:1** (< 4.5:1, WCAG 1.4.3) | compute #1B7F5B on 10 % tint | Darken `accent-strong` to #197655 | Done: 4.86:1 on tint, 5.58:1 on white | Calculated |
| F-04 | Medium | All forms | Input borders 1.89:1 against white (WCAG 1.4.11 needs 3:1) | compute muted/40 | Border `muted/70` | Done: 3.43:1 | Calculated |
| F-05 | **High** | Editor → Review → events | After publishing, events still said "not published yet" until a reload (found by E2E) | add event → publish v2 → list unchanged | Invalidate the events query when a job finishes | Done (`PublishPanel.vue`) | E2E "lifecycle event is published as version 2" PASS |
| F-06 | Medium | Catalogue, editor | Draft vs published unclear: catalogue status said "Draft" for published products; the editor header showed no publication state | open /app/products | Catalogue: "Active"/"Published vN"; editor header badge: Published version N / has unpublished changes / Publishing… / Not published yet | Done | E2E PASS; screenshot 03, 05 |
| F-07 | Medium | All, Albanian | Terminology: "draft" (English loanword), "ankoruar" (literal "anchored"), batch "seri" (confusable with serial number), facility "Objekti" (means object/building), draft revision translated "versioni" (collides with published version), mixed "Shuma kontrolluese"/"gjurma", "ID e zinxhirit" | read sq.json | 36 strings changed: skicë, regjistruar në blockchain, parti prodhimi / numri i partisë, njësia e prodhimit, redaktimi, gjurma (SHA-256), ID e rrjetit (chain ID), kontrata inteligjente, E mëparshme / Tjetër | Done | i18n parity test PASS. **Needs native-speaker confirmation** |
| F-08 | Low | Home | System status showed developer text in English ("registry: OK (HTTP 404)") | open / | Localised names, available / not available; raw detail kept as tooltip | Done | Manual |
| F-09 | Low | Publish panel | Nested live regions (wrapper `aria-live` + inner `role=status/alert`): duplicate announcements | read DOM | One role per message | Done | **Not tested with a real screen reader** |
| F-10 | Low | Spinner, composition bar | Animation ignored `prefers-reduced-motion` | OS setting | Global reduced-motion rule in `main.css` | Done | Not tested with the OS setting |
| F-11 | Low | Verification details | "Checked at" showed a raw ISO timestamp | open technical details | Localised date | Done | Manual |
| F-12 | Medium | All dates, Albanian | Chrome's ICU has no Albanian month names: dates showed "8 M12 2026" or English | Albanian UI in Chrome | Explicit Albanian formatter (`features/dates.ts`, "8 dhjetor 2026, 14:58") | Done | Unit test PASS; screenshot 04 |
| F-13 | Medium | Public passport | Manufacturer shown without saying it is self-declared | open /p/{id} | Note under the manufacturer: declared by the manufacturer, identity not independently verified | Done | Manual; screenshot 01 |
| F-14 | Low | Publish panel, Albanian 320 px | Longer Albanian headers widened the version table → page overflow | 320 px sq → Review | Table scroll container, `min-w-0`, on-chain index column hidden below 640 px (still on the public technical details) | Done | Audit + E2E reflow (now also in sq) PASS |
| F-15 | Low | Catalogue (tablet) | Table scrolls inside its card; the scroll area was not keyboard-focusable (WCAG 2.1.1) | 768 px | `tabindex=0`, `role=region`, label | Done | Manual |
| F-16 | Low | Public passport, Albanian | Numbers use a decimal point (Chrome ICU fallback), e.g. 6.5 kg instead of 6,5 | sq public page | Explicit sq number formatting | **Open** (inputs already accept a comma) | — |
| F-17 | Info | Version history | Several "View" buttons had the same name | screen reader list | "View version N" | Done | E2E uses it |
| F-18 | Info | Publish, delete event | Native `window.confirm` dialogs: accessible but unstyled | — | Keep for the deadline | Accepted | — |
| F-19 | Info | Demo data | Each E2E run publishes real TARs and leaves E2E-CHAIR-* products in the demo catalogue | `npm run e2e` | Archive them before the demo, or run E2E on a separate stack | **Open** | — |

## Checks that passed without changes
- Labels on every input, select and textarea (E2E). Images have `alt`. One `h1` per page with no skipped heading levels on the public passport (E2E). The skip link is the first Tab stop and becomes visible. Focus outline is 3 px. `html lang` follows the language switch, and the switch uses `aria-pressed`.
- The verification result is `role=status`. Errors use `role=alert`.
- Hashes and TAR IDs wrap (`break-all`) at 320 px.
- The QR code is visible on a phone viewport.
- The public page states the limits of the proof: integrity only, not authenticity or compliance, local test chain.
- The interface separates draft (editor, "Skicë", unpublished events), pending (spinner + status text, never success before SUCCEEDED), failed (plain-language code + previous version stays public), unknown (check-the-registry button, publishing blocked), verified / mismatch / unavailable (icon + text + colour, never colour alone).

## Screenshots (real stack, 2026-12-08)
| File | Shows |
|---|---|
| [01-public-passport-sq-375.png](screenshots/01-public-passport-sq-375.png) | Public passport, Albanian, 375 px, Verified |
| [02-tamper-mismatch-sq-375.png](screenshots/02-tamper-mismatch-sq-375.png) | Tamper demo: Nuk përputhet + changed field |
| [03-editor-badge-sq-375.png](screenshots/03-editor-badge-sq-375.png) | Editor header: draft revision + "Publikuar: versioni 2" |
| [04-publish-panel-history-sq-375.png](screenshots/04-publish-panel-history-sq-375.png) | QR, version history with Albanian dates |
| [05-catalogue-768.png](screenshots/05-catalogue-768.png) | Catalogue at 768 px, table scrolls inside its card |

## Not covered (manual)
- Physical phone scan (MOB-01).
- Real screen readers (NVDA/TalkBack/VoiceOver).
- OS reduced-motion and 200 % zoom.
- Native-speaker review of the Albanian copy.
- Safari/WebKit: E2E ran in Google Chrome desktop and Pixel 7 emulation only.
