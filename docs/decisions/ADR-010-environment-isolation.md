# ADR-010 — Environment isolation

- **Status:** Proposed
- **Decision:** Each developer runs their own PostgreSQL, Registry and Anvil. TAR IDs, contract addresses and profile TAR IDs are **environment data**, stored in the DB or in `.env`, never in source code. Seeds create drafts. Real TARs are created by running the seed-publish script on each environment. The demo machine gets a fresh, scripted initialisation.
- **Consequences:** A TAR ID from machine A will not resolve on machine B. That is expected and documented.
