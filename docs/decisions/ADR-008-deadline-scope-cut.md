# ADR-008 — Scope cut for the 13 Dec 2026 deadline

- **Status:** Proposed. **Needs team approval.**
- **Context:** The official brief says "a working PoC takes a couple of days" and scores 70 % on working Registry API use that matches the report. The internal brief asks for a production platform. 5.5 days remain.
- **Decision:** Build the P0 list in docs/MVP_SCOPE.md. Postpone evidence, TAR profiles, revocation, CI and the integrated Nginx compose to P1 (only after the full journey works). Move partner roles, approvals, GS1 resolver, backups and testnet to P2. Documentation is written for what exists, plus short research docs that feed the report. The 100+ documents listed in the brief are created only when they would have real content.
- **Reason:** A small PoC that works and is described honestly scores better than a large one that is half finished.
- **Trade-offs:** Less to show for "platform" ambitions. We present them as roadmap.
- **Consequences:** Feature freeze Sat 12 Dec 12:00 CET. Submit by Sun 13 Dec 18:00 CET.
