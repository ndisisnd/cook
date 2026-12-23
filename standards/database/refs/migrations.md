---
last_reviewed: 2026-12-23
---

# Safe Migrations on Live Tables

This recipe holds for every engine. Each engine's own lock and `ALTER TABLE` rules live in its file: `refs/postgresql.md`, `refs/mysql.md` or `refs/sqlite.md`. The Supabase CLI workflow lives in `supabase/refs/migrations.md`.

## Major — Expand-contract recipe

Each step is its own migration or deploy:

1. **Expand:** add the new column (nullable, no volatile default).
2. **Dual-write:** deploy code that writes both the old and the new column.
3. **Backfill:** copy old to new in batches, never in one long transaction. Skip rows whose old value is `NULL`, or the loop never ends. The batch statement differs by engine.
4. **Switch reads:** deploy code that reads the new column.
5. **Stop writes:** deploy code that no longer writes the old column.
6. **Contract:** drop the old column in a later migration.
