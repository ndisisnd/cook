---
last_reviewed: 2026-12-17
---

# Database Tooling Kit

Copy-ready migration linting with Squawk (`squawk-cli` 2.75.0 at `last_reviewed`). Proven by cook's `kits/database/` sample. Supabase projects also run the advisors in `supabase/refs/tooling.md`.

## Major — Squawk

```toml
# .squawk.toml
pg_version = "15.0"                       # your production major version
excluded_rules = ["prefer-robust-stmts"]
```

```bash
npx squawk-cli@2.75.0 migrations/*.sql   # or supabase/migrations/*.sql, prisma/migrations/*/migration.sql
```

- **Run Squawk on every new migration file in CI and fix what it reports before merging.** It checks the SQL your ORM generates too, so lint the generated file, not the schema file.
- **What it enforces:** `require-lock-timeout` and `require-statement-timeout` (set both at the top of each file), `require-concurrent-index-creation`, `constraint-missing-not-valid` and `adding-foreign-key-constraint` (add `NOT VALID`, then `VALIDATE CONSTRAINT`), `adding-field-with-default` (a volatile default such as `gen_random_uuid()` or `clock_timestamp()` rewrites the table; `now()` is stable and does not), and `changing-column-type` (use the expand-contract recipe in `refs/migrations.md`).
- **Squawk cannot see that your migration tool wraps each file in a transaction,** so the `CONCURRENTLY` rule in `refs/migrations.md` still applies.
