# T-B05 handover for Developer B: phone and quality pass

Prepared by Developer A + AI, 2026-12-08, after Phase 4. Owner: **Developer B**. Nothing in B's files was changed in Phase 4.

## What to run
- Integrated stack: `docker compose up -d --build --wait`, then `docker compose exec api python -m app.scripts.seed` → http://localhost:8080 (or `http://<LAN-IP>:8080` on a phone). Guide: [DEPLOYMENT.md](../deployment/DEPLOYMENT.md).
- Dev loop (hot reload): compose.dev + uvicorn + worker + `npm run dev` (README). Both can run at the same time; they have separate data.
- Demo passports already on the integrated stack: TP-DFHZZ9B19W and TP-B11JMAQ83S (v1 + v2 each). These IDs exist only in Developer A's environment.

## Changes B needs to know
- **No API change in Phase 4.** The frontend still calls relative `/api/v1/...`; nginx proxies it. Do not add absolute API URLs or `VITE_*` secrets.
- nginx serves `index.html` for every unknown path (history mode), so the SPA's catch-all "not found" route must stay.
- Session cookie works over plain HTTP on the LAN (`COOKIE_SECURE=false` in the demo). State-changing requests must come from an allowed Origin (`DEMO_PUBLIC_APP_URL`, localhost:8080, 127.0.0.1:8080).
- QR codes encode `DEMO_PUBLIC_APP_URL/p/{publicId}`.

## Screens to review (built by A + AI in Phase 3, never reviewed by B)
| Screen / component | File | Check |
|---|---|---|
| Publish panel (statuses QUEUED, PROCESSING, SUCCEEDED, FAILED + code, UNKNOWN + "check the registry", blocked reasons, no-changes) | `components/PublishPanel.vue` | wording, focus after actions, `aria-live` on status changes, colour is not the only signal |
| Lifecycle events (list, add form, delete unpublished) | `components/LifecycleEvents.vue` | date/time input on mobile, validation messages, delete confirm (uses `window.confirm`) |
| Version history + QR (download PNG/SVG, print) | `PublishPanel.vue` | table on 320–375 px, QR alt text, print layout |
| Public passport | `views/public/PublicPassportView.vue` | 320 px layout, heading order, language switch, long text, missing optional fields, `?version=` switching |
| Verification card (VERIFIED, MISMATCH, UNAVAILABLE, NOT_REGISTERED, INVALID_PROOF; technical details) | `components/VerificationCard.vue` | plain-language copy, no overclaiming (it proves integrity, not authenticity or compliance), long hashes wrap |
| Tamper demo | public passport page | it must be obvious this is a simulation and the stored record stays verified |
| Catalogue passport column | `views/app/ProductsView.vue` | small screens |

## Translations
Keys added in Phase 3 (both `sq.json` and `en.json`, parity checked by a unit test): `publish.*`, `events.*`, `passport.*`, `verify.*`, `tamper.*`, `products.passport`, `products.notPublished`. **The Albanian copy was written by A + AI and needs a native-speaker review** (terminology: "gjurmë gishtash"/fingerprint, "zinxhir blloqesh", event types).

## Accessibility checklist (WCAG 2.1 AA, MOB-01)
Keyboard-only path through login → editor → publish; visible focus; contrast of status colours; form labels and error association; touch targets ≥ 44 px; zoom 200 %; screen reader announces publish status changes and the verification result; `lang` attribute follows the selected language.

## Required end-to-end scenarios (Playwright, happy path first)
1. Sign in as owner → open DEMO-CHAIR-001 → Review → Publish → wait for SUCCEEDED → QR visible.
2. Open the public URL in a new context (no cookie) → "Verified" shown.
3. Add a lifecycle event → publish v2 → public page shows v2; switch to v1 → "Older version" + Verified.
4. Tamper demo → MISMATCH with the changed field; reload → still Verified.
5. Viewer role cannot publish (button absent / 403 handled).
6. Unknown `/p/TP-0000000000` → not-found page; refresh on `/p/{id}` works.
7. Language switch sq ↔ en on the public page.

Run them against `http://localhost:8080` (integrated stack). Publishing creates real TARs on the demo chain: fine, but do not reset the volumes.

## Physical phone test (manual, MOB-01)
1. PC and phone on the same Wi-Fi (no guest network / client isolation).
2. `.env`: `DEMO_PUBLIC_APP_URL=http://<PC Wi-Fi IP>:8080`; `docker compose up -d`.
3. Phone browser: `http://<IP>:8080/` loads → scan the QR from the publish panel → passport opens → "Verified".
4. Record: phone model, OS, browser, result, screenshot in `docs/testing/TEST_RESULTS.md` (PASS/FAIL, never assumed).
