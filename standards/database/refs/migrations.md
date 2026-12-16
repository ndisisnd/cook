---
last_reviewed: 2026-12-16
---

# Safe Migrations on Live Tables

The Supabase CLI workflow lives in `supabase/refs/migrations.md`.

## Critical — Locks and table rewrites

- **Start each migration that touches a live table with `SET lock_timeout = '5s'` (or similar) and a `statement_timeout`.** A blocked DDL statement then fails fast instead of queuing all traffic behind it.
- **Run `CREATE INDEX CONCURRENTLY` outside a transaction block.** It cannot run inside one, and most migration tools (Prisma, TypeORM, Flyway, the Supabase CLI) wrap each file in a transaction, so use the tool's no-transaction option or a separate migration.
- **Add a column without a volatile default.** `ADD COLUMN ... DEFAULT <constant>` is metadata-only (PG11+), but a volatile default (`now()`, `random()`, `gen_random_uuid()`) rewrites the whole table. Add the column without it, then backfill.
- **Add `NOT NULL` to an existing column through a validated `CHECK (col IS NOT NULL) NOT VALID` first, then `SET NOT NULL`**, which then skips the full-table scan (PG12+). On PG18+ you can add `NOT NULL ... NOT VALID` directly and validate it later.
- **Treat an `ALTER COLUMN ... TYPE` that rewrites the table as an expand-contract change**, using the recipe below.
- **Retire an old partition with `DETACH PARTITION ... CONCURRENTLY` (PG14+), then `DROP TABLE` it.** A plain `DETACH` takes an `ACCESS EXCLUSIVE` lock on the parent, and a bulk `DELETE` is slow and bloats the table. The concurrent form must run outside a transaction and is not allowed when the parent has a default partition.

## Major — Expand-contract recipe

Each step is its own migration or deploy:

1. **Expand:** add the new column (nullable, no volatile default).
2. **Dual-write:** deploy code that writes both the old and the new column.
3. **Backfill:** copy old to new in batches, never in one long transaction.
4. **Switch reads:** deploy code that reads the new column.
5. **Stop writes:** deploy code that no longer writes the old column.
6. **Contract:** drop the old column in a later migration.

```sql
-- 3. Backfill in batches (repeat until 0 rows are updated)
UPDATE orders SET order_status = status
WHERE id IN (SELECT id FROM orders WHERE order_status IS NULL AND status IS NOT NULL
             ORDER BY id LIMIT 5000);
ALTER TABLE orders ADD CONSTRAINT orders_order_status_nn CHECK (order_status IS NOT NULL) NOT VALID;
ALTER TABLE orders VALIDATE CONSTRAINT orders_order_status_nn;
```
