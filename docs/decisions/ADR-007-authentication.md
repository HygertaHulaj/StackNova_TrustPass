# ADR-007 — Authentication

- **Status:** Proposed
- **Decision:** Email and password, hashed with **Argon2id** (`argon2-cffi`). On login, the server issues a short-lived JWT (HS256, 8 h, claims `sub` and `exp`) in an **HttpOnly, Secure (in production), SameSite=Strict** cookie. Logout clears the cookie. Each request re-checks that the user and organisation are active in the database. Every private query is scoped by the caller's `organization_id`, and a resource from another organisation returns **404**. Roles: OWNER, EDITOR, PUBLISHER, VIEWER (MVP: seeded users are OWNER and PUBLISHER). Simple per-IP throttling on login.
- **Deferred:** refresh tokens, revocation list, password reset, MFA (P2). Without refresh tokens there is no revocation before the token expires, which is a documented limitation.
- **Reason:** SameSite=Strict together with a JSON-only API removes the need for a separate CSRF token at PoC scope. There is no token in JS-readable storage.
- **Security:** `JWT_SECRET` comes from the environment and is never committed. OWASP API1 (BOLA) and API5 (BFLA) are covered by the tenant-guard dependency and role checks.
