---
last_reviewed: 2026-12-16
---

# PostgreSQL Depth

Supabase RLS rules live in `supabase/refs/rls.md`.

## Critical — Transaction-mode poolers

- **Replace session state with transaction-scoped forms.** Use `SET LOCAL` inside a transaction (or connection-string parameters) instead of a session `SET`, and `pg_advisory_xact_lock` instead of `pg_advisory_lock`.
- **Use a direct or session-mode connection for `LISTEN`/`NOTIFY`, `WITH HOLD` cursors and temp tables that span transactions.**
- **Do not use SQL-level `PREPARE` through a transaction pooler.** Protocol-level prepared statements need PgBouncer 1.21+ with `max_prepared_statements` above 0; otherwise disable them in the driver. With Prisma 6 and 7, add `?pgbouncer=true` to the pooled URL for PgBouncer below 1.21 or Supabase's transaction pooler (port 6543).
- **Run migrations over a direct or session-mode connection, not the transaction pooler.** Prisma reads that direct URL from `prisma.config.ts`; without it, migrations fail with `prepared statement "s0" already exists`.

## Critical — Row-level security outside Supabase

- **Write one policy per operation, use `WITH CHECK` on `INSERT` and `UPDATE`, and index the predicate columns.**
- **Create every view over RLS-protected tables `with (security_invoker = true)` (PG15+).** Otherwise the view runs with its owner's rights and bypasses RLS.
- **Wrap stable session lookups in a scalar subquery, such as `(SELECT current_setting('app.tenant_id'))`,** so they run once per statement instead of once per row.

## Critical — Hardening

- **Never bind identifiers, `ORDER BY` columns or sort directions from input; validate them against an allow-list.** In PL/pgSQL, build dynamic SQL with `format('%I', ...)` and pass values with `EXECUTE ... USING`.
- **Require TLS: `sslmode=verify-full` with the CA in `sslrootcert` in clients, and TLS 1.2+.** The libpq default `prefer` does not stop a man-in-the-middle. Never disable authentication for local connections.

## Major — SQL traps

- **Use `IS DISTINCT FROM` for null-safe inequality.** `NOT (val = 'x')` skips rows where `val` is `NULL`.
- **Serve substring `ILIKE '%x%'` with a `pg_trgm` GIN index (`gin_trgm_ops`).** `ILIKE` ignores a plain B-tree index, and an index on `lower(col)` does not help it either. For case-insensitive equality, query `lower(col) = lower($1)` with an index on `lower(col)`, or use `citext` or a nondeterministic collation.
- **Query `jsonb` with `@>` against a GIN index on the column, or add an expression index for one hot key.** A GIN index serves `@>`, `?`, `@?` and `@@`, but not `->>`; `data->>'level' = 'error'` needs `CREATE INDEX ON logs ((data->>'level'))`.

## Major — Version-gated features

Use these only when the deployed server version is confirmed.

- **PG17:** `JSON_TABLE()`, `MERGE ... RETURNING` with `merge_action()`, `COPY ... (ON_ERROR ignore)`, and `transaction_timeout`.
- **PG18:** generated columns are virtual by default, so add `STORED` to persist or index one; `RETURNING old.col, new.col` on `INSERT`, `UPDATE`, `DELETE` and `MERGE`.
- **PG19:** `REPACK (CONCURRENTLY)` replaces `VACUUM FULL` and `CLUSTER` without blocking reads and writes; `INSERT ... ON CONFLICT DO SELECT ... RETURNING` returns the existing row.
