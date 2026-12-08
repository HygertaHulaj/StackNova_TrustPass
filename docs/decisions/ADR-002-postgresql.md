# ADR-002 — PostgreSQL as the application store and job queue

- **Status:** Proposed
- **Context:** We need relational integrity (tenants, versions), JSONB for category attributes, and a durable job queue.
- **Alternatives:** SQLite; PostgreSQL plus Redis or RabbitMQ.
- **Decision:** PostgreSQL 17 only. Jobs use `SELECT … FOR UPDATE SKIP LOCKED` plus `pg_advisory_lock` to serialise Registry writes.
- **Reason:** One dependency gives us constraints, partial unique indexes (one active job per passport) and transactions.
- **Trade-offs:** Polling latency of about 1 s for jobs, which is acceptable.
- **Security:** The database stays on the internal network in the integrated compose.
- **Consequences:** Alembic migrations owned by Developer A (see docs/database/MIGRATION_POLICY.md).
