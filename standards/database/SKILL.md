---
name: database
description: Database standards for PostgreSQL persistence and Redis caching. Use when designing schemas, writing migrations, optimizing queries, configuring Redis, or implementing cache invalidation.
metadata:
  triggers:
    files:
      - '**/*.entity.ts'
      - 'prisma/schema.prisma'
      - 'prisma/migrations/*/migration.sql'
      - '**/migrations/*.sql'
      - 'drizzle.config.ts'
      - 'drizzle/**/*.sql'
      - '**/redis.config.ts'
    keywords:
      - postgres
      - postgresql
      - prisma
      - TypeOrmModule
      - PrismaService
      - PostgresModule
      - redis
      - ttl
      - eviction
  targets: "PostgreSQL 15+ (current: 19; 17/18/19-only features flagged) · Redis 7.2+ / Valkey 8+"
  last_reviewed: 2026-12-16
---

# Database Standards

This shelf covers PostgreSQL schemas, migrations and queries, and Redis or Valkey caching. Supabase-specific rules (grants, `auth.uid()`, keys, the Supabase CLI) live in `supabase`.

Targets: PostgreSQL 15+ (current: 19; the floor becomes PostgreSQL 16+ when 15 reaches end of life on 2027-11-11), Redis 7.2+ and Valkey 8+.

## Tools first

If the project lints migration SQL with squawk, run it and fix what it reports. The rules below still apply, because squawk cannot see ORM schema files or know which columns deployed code still reads.

## Critical — Migrations

- **Make every schema change an explicit, version-controlled migration, and keep ORM schema sync for local development only.** TypeORM: never `synchronize: true` outside local dev. Prisma: run `prisma migrate deploy` in CI and production; `migrate dev` and `db push` are dev-only. Drizzle: use `drizzle-kit generate` and `migrate` for shared environments; `drizzle-kit push` is for prototyping only. Sync and push can drop columns, and their data, without asking.
- **Never rename or drop anything that deployed code still reads; use expand-contract for destructive or renaming changes.** Old and new app versions run side by side during a deploy. The recipe is in `refs/migrations.md`.
- **On live tables, set `lock_timeout`, build indexes `CONCURRENTLY`, and add `FOREIGN KEY` and `CHECK` constraints `NOT VALID`, then `VALIDATE CONSTRAINT` in a separate step.** Without them, one blocked DDL statement queues all traffic behind it. Details are in `refs/migrations.md`.
- **Write Row-Level Security as explicit SQL in the migration.** Generated ORM migrations do not capture RLS policies.

## Critical — Connections and roles

- **Behind a transaction-mode pooler (PgBouncer `pool_mode = transaction`, Supavisor), do not rely on session state.** Each transaction can run on a different server connection, so a session `SET` leaks to other clients, and session advisory locks, `LISTEN`, SQL `PREPARE` and temp tables break. The fixes are in `refs/postgresql.md`.
- **Never let the app connect as the table owner, a superuser, or a role with `BYPASSRLS`.** Those roles skip RLS policies, so tenant isolation silently does nothing. Use a dedicated app role with separate credentials per environment, and run `ALTER TABLE ... FORCE ROW LEVEL SECURITY` if the owner role must also serve app traffic.

## Major — Schema

- **Enforce integrity in the database: primary keys, foreign keys, `NOT NULL`, `CHECK`, `UNIQUE`.**
- **Use `timestamptz`, `text`, `numeric` or integer minor units for money, and `GENERATED ALWAYS AS IDENTITY` or UUIDs for keys.** Generate UUIDs with `uuidv7()` on PG18+ (time-ordered, index-friendly) or `gen_random_uuid()` before 18, and do not add `uuid-ossp`. Keep `jsonb` for genuinely dynamic data, not stable relational data.

## Major — Queries and transactions

- **Paginate every list query, with keyset pagination for deep pages.**
- **Index every foreign-key column and every column used in hot filters, joins and RLS predicates.** Postgres does not index foreign keys for you.
- **Use `NOT EXISTS` instead of `NOT IN` when the subquery or list can contain `NULL`.** `val NOT IN (1, NULL)` is never true, so the query silently returns no rows.
- **Filter timestamps with a half-open range, not `BETWEEN`.** Write `created_at >= '2026-01-01' AND created_at < '2026-02-01'`; `BETWEEN` includes both ends and double-counts boundary rows.
- **Never repeat the target table in the `FROM` of an `UPDATE ... FROM`.** The repeat is a second, unrelated copy of the table, so the update hits every row. Join only the other tables, correlate in `WHERE`, and make sure each target row matches at most one `FROM` row, or Postgres picks one unpredictably.
- **Keep transactions short, and never make network calls inside one.** A payment, email or HTTP call inside one holds locks and blocks vacuum while it waits. Commit as soon as the unit of work is done, and set `idle_in_transaction_session_timeout` (and `transaction_timeout` on PG17+).

## Major — Redis and Valkey

- **Use Redis or Valkey as a cache, queue or coordination layer, never as the only store of critical business data.**
- **Give every non-permanent key a TTL, and add TTL jitter on high-volume keys.** Namespace keys with colons (`app:user:123`).
- **Use cache-aside and delete the key on write.** On a miss, load from the database and set the key with a TTL. On a write, update the database and then delete the key; never update the cache and the database as two non-atomic steps.
- **Never run `KEYS` in production; use `SCAN`.** Delete large keys with `UNLINK`, and bound every range read (`LRANGE`, `ZRANGE`, `HGETALL`, `SMEMBERS`) on a collection that can grow.
- **Make multi-step updates atomic with Redis Functions (`FCALL`), `MULTI`/`EXEC` or a Lua script**, not a read-modify-write from the app. Use pipelines for bulk work.
- **Reuse one long-lived client per process, with connect and command timeouts, exponential-backoff retries and an `error` listener.** `ioredis` and `node-redis` multiplex rather than pool, so never connect per request. Open dedicated connections only for blocking commands (`BLPOP`, `XREAD BLOCK`) and Pub/Sub subscribers. Without an `error` listener, a dropped connection crashes the Node process.
- **In production, use ACL users, TLS, and disabled dangerous commands, and never expose the Redis port publicly.** Block commands per ACL user, for example `ACL SETUSER app ... -flushall -flushdb -config -keys -debug`.
- **Treat a move between Redis and Valkey, or an upgrade from Redis 7.2 to 7.4 or 8, as a licensing decision and flag it.** Redis up to 7.2.4 and Valkey are BSD-3-Clause; Redis 7.4 is RSALv2/SSPLv1, and Redis 8+ adds AGPLv3 as a third option.
