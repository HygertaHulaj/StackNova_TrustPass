# Handover: 2026-12-11, UX polish for the demo video (AI-assisted)

**Branch:** `feature/ux-demo-polish` (from `248fa3a`, = `main`). Nothing committed. Frontend only; no API contract change.
**Developer B:** this touches your area, please review.

## Changed
- **Dashboard** (`DashboardView.vue`): the old "Drafts / Drafts ready to publish" counters counted every product's working draft, so 14 drafts were shown while 13 were published. Now: active products, published passports, not yet published, revoked, certificates expiring within 60 days. Also latest passports and recent activity (owners only), and quick actions. Data comes from existing endpoints (`/dashboard/summary`, `/passports`, `/evidence`, `/audit-log`).
- **Products list:** a revoked passport shows "✕ Revoked vN" (status joined from `/passports`) instead of "Published vN".
- **Public passport** (`PublicPassportView.vue`): gradient hero with a live trust badge (driven by the real verify result; red "Revoked · record verified" for revoked passports), quick facts, `VerifySequence.vue` (4 paced steps describing what the backend does; result shown only once the backend has answered; no pacing with reduced motion), `HashCompare.vue` (both fingerprints, differing characters marked; also used by the tamper demo), stacked materials bar, one "Product journey" timeline replacing "Product history" + "Version history".
- **Publish panel:** 3-step progress (queued → Registry + chain write → independent check) from the worker's real QUEUED/PROCESSING states; the last step is ticked only on SUCCEEDED. Success card with "Open public page".
- en/sq strings added. **The new Albanian strings need a native review.**
- Demo stack `web` container rebuilt from this working tree (rebuild from another branch to undo).

## Second pass: consistency across all app pages
- New shared pieces in `src/components/ui/`: `Pagination.vue` ("Showing a–b of n", rows per page, numbered pages), `PageHeader.vue`, `StatusBadge.vue` (icon + text, not colour alone), `tone.ts`; `src/features/paging.ts` (`usePaged`, client-side paging for lists the API returns whole).
- Pagination on every list: Products and Activity (server-side, page size now selectable), Passports, Certificates, QR codes (client-side). QR "Print all labels (n)" still prints every label, not only the page on screen.
- Passports: search (name, SKU, passport ID). Certificates: active filter shown with "Show all".
- Editor: equal-height step tabs with step state (✓ done, ! readiness issue, from the readiness endpoint); compact numbered stepper on phones; "Back to <step>" / "Next: <step>" buttons; a note on revoked passports. Composition row buttons aligned with the inputs.
- Layout: menu icons, user initials, a menu drawer on phones (Escape closes it, `inert` while closed), content max width.
- Tables become cards below 768 px (Products, Passports, Certificates).
- Shared table classes `tp-th`, `tp-td`, `tp-page-btn`, `tp-step-dot` in `main.css`.
- E2E: step-tab clicks in `journey.spec.ts` / `access.spec.ts` are scoped to the `Steps` navigation.

## Tests
See TEST_RESULTS (2026-12-11 UX row). Playwright E2E not run (it writes real TARs; demo data changes were declined).

## Demo-video dataset (Developer A area: please review)
- `backend/app/scripts/seed.py`: adds ORG-DEMO-03 "Demo Woodworks Prishtina (synthetic)" and its owner `demo@demo-furniture.example` (same `SEED_DEMO_PASSWORD`). Existing orgs and data untouched.
- New `backend/app/scripts/demo_showcase.py`: builds 5 synthetic products through the API and publishes them one at a time (details: docs/database/SEED_DATA.md). Already run on the demo stack; backend image rebuilt.
- Public passports for the video: table `TP-AW62GJEGR1` (v2, documents, inspection), chair `TP-ARZYG4ES26` (certificate expiring soon), shelf `TP-71EQ5CH18K`, revoked bed `TP-D7M0M9QPG6`; coffee table left unpublished. Public IDs are per environment: a fresh stack gets new ones.

## Demo script
- `docs/demo/DEMO_SCRIPT.md` (draft): 2-minute shot list with a ~250-word voice-over, a terminal `cast call getChecksum` shot (output checked against the public page), recording checklist, retake options (publishing is permanent) and claims to avoid. Not recorded yet.

## E2E and report (same session)
- Playwright E2E 18/18 PASS on the real stack after fixing two selectors in `journey.spec.ts`; T-S05 recorded in docs/testing/END_TO_END_TESTS.md.
- Report draft: docs/COMPETITION_REPORT_DRAFT.md (plain structure until the Compellio template is found, Q-01). Please review the claims and the adoption section together.

## Fresh-clone test and README for judges
- A clean clone of `209dc11` builds and starts in 117 s with no cache; the README commands, E2E 18/18 and the judges' tour pass (TEST_RESULTS).
- Bug found and fixed: the coffee-table draft for the live publication lacked repair instructions, so it could not be published. `demo_showcase.py` now fills it and checks readiness; the demo stack is updated.
- README: the stale "Phase 1 / no screens yet" status is replaced by the current status, a "For judges" section and "What works".
- Leftover: Docker volumes `trustpass-fresh_anvil-state`, `_postgres-data`, `_registry-data` from the test (safe to delete; not removed without approval).

## Not done
- Landing page, login and tamper "before/after" redesign were not in the approved scope.
