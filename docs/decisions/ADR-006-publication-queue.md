# ADR-006 — Serialised publication queue

- **Status:** Proposed
- **Context:** "Register one TAR at a time: parallel registrations are not supported." (guide). The Registry rewrites a CSV index with no lock. POST takes 4 s or more because of hard sleeps in the code.
- **Decision:** `POST /passports/{id}/publish` validates, freezes the payload, inserts a `publication_jobs` row (QUEUED) and returns 202. One worker process claims jobs with `FOR UPDATE SKIP LOCKED` while holding `pg_advisory_lock(<const>)`, so at most one Registry write runs at any time. A partial unique index allows one active job (QUEUED/PROCESSING/UNKNOWN) per passport. External calls run **outside** database transactions.
- **Failure policy:** Connection refused or a 4xx response before the request was sent sets the job to FAILED, and it is safe to retry manually. A timeout, connection reset or 5xx after the request was sent sets it to **UNKNOWN**, with no automatic retry. Reconcile by searching `POST /TAR/find` for the job's nonce (`publicationJobId` in the payload), then complete it or mark it FAILED manually. The previous published version always stays current.
- **Trade-offs:** Throughput is one TAR at a time, which is fine for a PoC.
- **Consequences:** No exactly-once guarantee is claimed.
