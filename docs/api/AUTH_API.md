# Authentication API (implemented, Phase 2)

Design: [ADR-007](../decisions/ADR-007-authentication.md). Contract: `contracts/openapi/openapi.json`. Errors are RFC 9457 `application/problem+json` with a stable `code`.

| Method + path | Body | Success | Errors |
|---|---|---|---|
| `POST /api/v1/auth/login` | `{email, password}` | 200 `MeOut`; sets cookie `tp_session` (HttpOnly, SameSite=Strict, Path=/api, 8 h; `Secure` outside development/test) | 401 `invalid_credentials` (same response for unknown user and wrong password); 429 `login_throttled` |
| `POST /api/v1/auth/logout` | — | 204, cookie cleared | — |
| `GET /api/v1/auth/me` | — | 200 `MeOut` `{id, email, fullName, memberships[{organizationId, organizationName, organizationIdentifier, role}]}` | 401 |

## Rules
- Passwords: Argon2id. Unknown users are verified against a dummy hash, so both cases take similar time.
- Session token: HS256 JWT (`sub`, `iat`, `exp`, `jti`) signed with `JWT_SECRET`. There is no server-side revocation list; logout clears the cookie (documented limitation).
- Throttle: 5 failures per 300 s per (client IP, email), **in memory, single API process** (documented limitation).
- CSRF defence in depth: SameSite=Strict, plus the origin guard on POST/PUT/PATCH/DELETE under `/api/`: a foreign `Origin` → 403 `origin_not_allowed`; a non-JSON body → 415.
- Tenant: `X-Organization-Id` is needed only when a user has several active memberships (400 `organization_required`); a user with none gets 403 `no_membership`.
- Roles: write = OWNER, EDITOR, PUBLISHER; VIEWER is read-only (403 `forbidden_role`). Publish (Phase 3) = OWNER, PUBLISHER.
- Audit: `auth.login` is recorded; the password is never logged.
