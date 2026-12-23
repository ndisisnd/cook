---
last_reviewed: 2026-12-23
---

# PostgreSQL

These rules hold for PostgreSQL only. Supabase RLS rules live in `supabase/refs/rls.md`. Targets: PostgreSQL 15+ (current: 19; the floor becomes PostgreSQL 16+ when 15 reaches end of life on 2027-11-11).

## Tools first

Lint every migration SQL file with Squawk (config in `refs/tooling.md`) and fix what it reports. On live tables it enforces `lock_timeout` and `statement_timeout`, `CONCURRENTLY` index builds, `NOT VALID` constraints, no volatile defaults, and no in-place column type changes. The rules below still apply, because Squawk cannot see ORM schema files or know which columns deployed code still reads.

## Critical — Migrations

- **Run `CREATE INDEX CONCURRENTLY` outside a transaction block.** It cannot run inside one, and most migration tools (Prisma, TypeORM, Flyway, the Supabase CLI) wrap each file in a transaction, so use the tool's no-transaction option or a separate migration.
- **Add `NOT NULL` to an existing column through a validated `CHECK (col IS NOT NULL) NOT VALID` first, then `SET NOT NULL`**, which then skips the full-table scan (PG12+). On PG18+ you can add `NOT NULL ... NOT VALID` directly and validate it later.
- **Retire an old partition with `DETACH PARTITION ... CONCURRENTLY` (PG14+), then `DROP TABLE` it.** A plain `DETACH` takes an `ACCESS EXCLUSIVE` lock on the parent, and a bulk `DELETE` is slow and bloats the table. The concurrent form must run outside a transaction and is not allowed when the parent has a default partition.
- **Write Row-Level Security as explicit SQL in the migration.** Generated ORM migrations do not capture RLS policies.

```sql
-- Backfill in batches (repeat until 0 rows are updated), then require the column
UPDATE orders SET order_status = status
WHERE id IN (SELECT id FROM orders WHERE order_status IS NULL AND status IS NOT NULL
             ORDER BY id LIMIT 5000);
ALTER TABLE orders ADD CONSTRAINT orders_order_status_nn CHECK (order_status IS NOT NULL) NOT VALID;
ALTER TABLE orders VALIDATE CONSTRAINT orders_order_status_nn;
```

## Critical — Roles

- **Never let the app connect as the table owner, a superuser, or a role with `BYPASSRLS`.** Those roles skip RLS policies, so tenant isolation silently does nothing. Use a dedicated app role with separate credentials per environment, and run `ALTER TABLE ... FORCE ROW LEVEL SECURITY` if the owner role must also serve app traffic.

## Critical — Transaction-mode poolers

- **Behind a transaction-mode pooler (PgBouncer `pool_mode = transaction`, Supavisor), do not rely on session state.** Each transaction can run on a different server connection, so a session `SET` leaks to other clients, and session advisory locks, `LISTEN`, SQL `PREPARE` and temp tables break.
- **Replace session state with transaction-scoped forms.** Use `SET LOCAL` inside a transaction (or connection-string parameters) instead of a session `SET`, and `pg_advisory_xact_lock` instead of `pg_advisory_lock`.
- **Use a direct or session-mode connection for `LISTEN`/`NOTIFY`, `WITH HOLD` cursors and temp tables that span transactions.**
- **Do not use SQL-level `PREPARE` through a transaction pooler.** Protocol-level prepared statements need PgBouncer 1.21+ with `max_prepared_statements` above 0; otherwise disable them in the driver. With Prisma 6 and 7, add `?pgbouncer=true` to the pooled URL for PgBouncer below 1.21 or Supabase's transaction pooler (port 6543).
- **Run migrations over a direct or session-mode connection, not the transaction pooler.** Prisma reads that direct URL from `prisma.config.ts`; without it, migrations fail with `prepared statement "s0" already exists`.

## Critical — Row-level security outside Supabase

- **Write one policy per operation, use `WITH CHECK` on `INSERT` and `UPDATE`, and index the predicate columns.**
- **Create every view over RLS-protected tables `with (security_invoker = true)` (PG15+).** Otherwise the view runs with its owner's rights and bypasses RLS.
- **Wrap stable session lookups in a scalar subquery, such as `(SELECT current_setting('app.tenant_id'))`,** so they run once per statement instead of once per row.

## Critical — Hardening

- **In PL/pgSQL, build dynamic SQL with `format('%I', ...)` for identifiers and pass values with `EXECUTE ... USING`.**
- **Require TLS: `sslmode=verify-full` with the CA in `sslrootcert` in clients, and TLS 1.2+.** The libpq default `prefer` does not stop a man-in-the-middle. Never disable authentication for local connections.

## Major — Schema

- **Use `timestamptz`, `text`, `numeric` or integer minor units for money, and `GENERATED ALWAYS AS IDENTITY` or UUIDs for keys.** Generate UUIDs with `uuidv7()` on PG18+ (time-ordered, index-friendly) or `gen_random_uuid()` before 18, and do not add `uuid-ossp`. Keep `jsonb` for genuinely dynamic data, not stable relational data.

## Major — SQL traps

- **Never repeat the target table in the `FROM` of an `UPDATE ... FROM`.** The repeat is a second, unrelated copy of the table, so the update hits every row. Join only the other tables, correlate in `WHERE`, and make sure each target row matches at most one `FROM` row, or Postgres picks one unpredictably.
- **Set `idle_in_transaction_session_timeout` (and `transaction_timeout` on PG17+).** An idle open transaction holds locks and blocks vacuum.
- **Use `IS DISTINCT FROM` for null-safe inequality.** `NOT (val = 'x')` skips rows where `val` is `NULL`.
- **Serve substring `ILIKE '%x%'` with a `pg_trgm` GIN index (`gin_trgm_ops`).** `ILIKE` ignores a plain B-tree index, and an index on `lower(col)` does not help it either. For case-insensitive equality, query `lower(col) = lower($1)` with an index on `lower(col)`, or use `citext` or a nondeterministic collation.
- **Query `jsonb` with `@>` against a GIN index on the column, or add an expression index for one hot key.** A GIN index serves `@>`, `?`, `@?` and `@@`, but not `->>`; `data->>'level' = 'error'` needs `CREATE INDEX ON logs ((data->>'level'))`.

## Major — Version-gated features

Use these only when the deployed server version is confirmed.

- **PG17:** `JSON_TABLE()`, `MERGE ... RETURNING` with `merge_action()`, `COPY ... (ON_ERROR ignore)`, and `transaction_timeout`.
- **PG18:** generated columns are virtual by default, so add `STORED` to persist or index one; `RETURNING old.col, new.col` on `INSERT`, `UPDATE`, `DELETE` and `MERGE`.
- **PG19:** `REPACK (CONCURRENTLY)` replaces `VACUUM FULL` and `CLUSTER` without blocking reads and writes; `INSERT ... ON CONFLICT DO SELECT ... RETURNING` returns the existing row.
