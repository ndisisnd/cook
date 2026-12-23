---
name: database
description: Database standards for PostgreSQL, MySQL and server-side SQLite persistence, and Redis caching. Use when designing schemas, writing migrations, optimizing queries, configuring Redis, or implementing cache invalidation.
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
      - mysql
      - mariadb
      - sqlite
      - prisma
      - TypeOrmModule
      - PrismaService
      - PostgresModule
      - redis
      - ttl
      - eviction
  targets: "PostgreSQL 15+ (current: 19; 17/18/19-only features flagged) · MySQL 8.4 and 9.7 LTS · SQLite 3.37+ · Redis 7.2+ / Valkey 8+"
  last_reviewed: 2026-12-23
---

# Database Standards

This shelf covers relational schemas, migrations and queries, and Redis or Valkey caching. The rules in this file hold for PostgreSQL, MySQL and SQLite. Each engine's own rules live in `refs/postgresql.md`, `refs/mysql.md` and `refs/sqlite.md`. Supabase-specific rules (grants, `auth.uid()`, keys, the Supabase CLI) live in `supabase`.

Targets: Redis 7.2+ and Valkey 8+. Each engine file states its own versions.

## Critical — Know the engine

- **Find out which database engine the project uses before you write SQL, a migration or a column type.** Read the ORM config, the connection URL in an example env file, or the driver package. If no engine file loaded with this one, the engine was not identified: say so, find it, and load `--database:postgresql`, `--database:mysql` or `--database:sqlite`. Never assume PostgreSQL, because locking, types and migration steps differ between engines.

## Critical — Migrations

- **Make every schema change an explicit, version-controlled migration, and keep ORM schema sync for local development only.** TypeORM: never `synchronize: true` outside local dev. Prisma: run `prisma migrate deploy` in CI and production; `migrate dev` and `db push` are dev-only (PlanetScale is the exception: see `refs/mysql.md`). Drizzle: use `drizzle-kit generate` and `migrate` for shared environments; `drizzle-kit push` is for prototyping only, and on SQLite read `refs/sqlite.md` before any generated migration runs. Sync and push can drop columns, and their data, without asking.
- **Never rename or drop anything that deployed code still reads; use expand-contract for destructive or renaming changes.** Old and new app versions run side by side during a deploy. The recipe is in `refs/migrations.md`.

## Critical — Dynamic SQL

- **Never build table names, column names, `ORDER BY` columns or sort directions from input; validate them against an allow-list.** Bound parameters protect values only, not identifiers.

## Major — Schema

- **Enforce integrity in the database: primary keys, foreign keys, `NOT NULL`, `CHECK`, `UNIQUE`.**
- **Store money as an exact decimal or as integer minor units, never as a floating-point number.** The right column types for each engine are in its own file.

## Major — Queries and transactions

- **Paginate every list query, with keyset pagination for deep pages.**
- **Index every foreign-key column and every column used in hot filters and joins.** PostgreSQL and SQLite do not index foreign keys for you; MySQL's InnoDB does when the constraint really exists.
- **Use `NOT EXISTS` instead of `NOT IN` when the subquery or list can contain `NULL`.** `val NOT IN (1, NULL)` is never true, so the query silently returns no rows.
- **Filter timestamps with a half-open range, not `BETWEEN`.** Write `created_at >= '2026-01-01' AND created_at < '2026-02-01'`; `BETWEEN` includes both ends and double-counts boundary rows.
- **Keep transactions short, and never make network calls inside one.** A payment, email or HTTP call inside one holds locks while it waits. Commit as soon as the unit of work is done.

## Major — Redis and Valkey

- **Use Redis or Valkey as a cache, queue or coordination layer, never as the only store of critical business data.**
- **Give every non-permanent key a TTL, and add TTL jitter on high-volume keys.** Namespace keys with colons (`app:user:123`).
- **Use cache-aside and delete the key on write.** On a miss, load from the database and set the key with a TTL. On a write, update the database and then delete the key; never update the cache and the database as two non-atomic steps.
- **Never run `KEYS` in production; use `SCAN`.** Delete large keys with `UNLINK`, and bound every range read (`LRANGE`, `ZRANGE`, `HGETALL`, `SMEMBERS`) on a collection that can grow.
- **Make multi-step updates atomic with Redis Functions (`FCALL`), `MULTI`/`EXEC` or a Lua script**, not a read-modify-write from the app. Use pipelines for bulk work.
- **Reuse one long-lived client per process, with connect and command timeouts, exponential-backoff retries and an `error` listener.** `ioredis` and `node-redis` multiplex rather than pool, so never connect per request. Open dedicated connections only for blocking commands (`BLPOP`, `XREAD BLOCK`) and Pub/Sub subscribers. Without an `error` listener, a dropped connection crashes the Node process.
- **In production, use ACL users, TLS, and disabled dangerous commands, and never expose the Redis port publicly.** Block commands per ACL user, for example `ACL SETUSER app ... -flushall -flushdb -config -keys -debug`.
- **Treat a move between Redis and Valkey, or an upgrade from Redis 7.2 to 7.4 or 8, as a licensing decision and flag it.** Redis up to 7.2.4 and Valkey are BSD-3-Clause; Redis 7.4 is RSALv2/SSPLv1, and Redis 8+ adds AGPLv3 as a third option.
