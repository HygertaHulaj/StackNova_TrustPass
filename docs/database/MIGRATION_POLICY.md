# Migration Policy

- Developer A owns Alembic migrations. B requests schema changes through a task or PR comment.
- Never edit or rewrite a migration that has been merged to `develop`. Create a new one.
- Keep a single head. Run `alembic heads` in CI (P1) and before every PR.
- Test every migration against a **fresh** database (`alembic upgrade head`) and as an upgrade from the previous revision.
- Destructive operations (dropping a column or table, narrowing a type) need approval from both developers and a note in the PR.
- The `passport_versions` immutability trigger is created in a migration and is never dropped.
- Seed data is synthetic and labelled (`Demo Furniture (synthetic)`, `@example.com` emails).
