# ADR-004 — Passport granularity

- **Status:** Proposed
- **Context:** ESPR allows model, batch or item level. The brief proposes a `product_units` table. Time is short.
- **Decision:** One passport per product record, with a `granularity` field (MODEL/BATCH/ITEM) and an optional batch or serial identifier on the product. The demo uses ITEM. No `product_units` table in the MVP.
- **Reason:** It shows a per-item passport without the extra modelling work.
- **Trade-offs:** Many items of one model need many product records until P2 adds units.
- **Consequences:** The schema leaves room for a later `product_unit_id` on passports.
