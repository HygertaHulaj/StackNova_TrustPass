# ADR-001 — Modular monolith

- **Status:** Proposed (2026-12-08)
- **Context:** Two developers have 5.5 days. The domain is small: auth, products, passports, verification.
- **Problem:** Choosing a deployment and code structure that both developers can work in at the same time without operational overhead.
- **Alternatives:** (a) microservices per module; (b) serverless functions; (c) one FastAPI codebase with feature modules, run as two processes (API and worker).
- **Decision:** (c). One backend image, entrypoints `api` and `worker`.
- **Reason:** Simplest to build, test and demo. Module boundaries keep the code organised.
- **Trade-offs:** The worker and API share one release cycle.
- **Security:** Fewer network surfaces. The worker is the only component that writes to the Registry.
- **Consequences:** The `backend/app/modules/*` layout. No message broker.
