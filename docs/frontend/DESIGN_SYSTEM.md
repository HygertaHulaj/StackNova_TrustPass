# Design System (foundation, Phase 1)

Tokens live in `frontend/src/assets/main.css` (Tailwind v4 `@theme`). Contrast was measured on 2026-12-08 (WCAG 2.x relative luminance).

| Token | Hex | Use | Contrast |
|---|---|---|---|
| `brand` | #145A49 | primary surfaces, headings | white on brand **8.11:1** |
| `brand-ink` / `ink` | #162B3A | body text, nav | on surface **13.78:1** |
| `accent` | #24A878 | **decorative or large graphics only** | **3.02:1 on white: fails AA for text** |
| `accent-strong` | #1B7F5B | links, buttons, status "ok" | **4.96:1** on white (AA) |
| `surface` | #F7F9F8 | page background | — |
| `muted` | #4B5B66 | secondary text | 6.65:1 on surface |
| `danger` / `warning` | #B42318 / #8A5A00 | errors / warnings | — |

The brief's proposed accent `#24A878` fails AA for normal text, so we **added `accent-strong`**.

Implemented so far: public layout (skip link, language switcher, sign-in link), app layout (sidebar or top nav on mobile), visible focus ring, an `aria-pressed` language toggle, `aria-live` status region, and `<html lang>` that follows the locale. Screens that are not built yet show an explicit "planned, not implemented (task ID)" placeholder. We never show fake data.

**Open for Developer B:** whether to adopt shadcn-vue / reka-ui (versions in TECHNOLOGY_STACK.md), typography choice, and component guidelines.
