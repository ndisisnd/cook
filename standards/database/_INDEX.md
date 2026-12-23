<!-- Hand-maintained routing index. Keep in sync with SKILL.md frontmatter. -->
# database Skills Index

## File Match (auto-check against the file you are editing)

| Skill | File pattern | Keywords |
| ----- | ------------ | -------- |
| **database** | `**/*.entity.ts`, `prisma/schema.prisma`, `prisma/migrations/*/migration.sql`, `**/migrations/*.sql`, `drizzle.config.ts`, `drizzle/**/*.sql`, `**/redis.config.ts` | postgres, postgresql, prisma, TypeOrmModule, PrismaService, PostgresModule, redis, ttl, eviction |
| database → migrations ref | `prisma/migrations/*/migration.sql`, `**/migrations/*.sql`, `drizzle/**/*.sql` | schema migration, db migration, database migration, sql migration, alter table, create index, add index |
| database → tooling ref | `.squawk.toml` | |
| database → postgresql ref | `**/*.entity.ts`, `prisma/schema.prisma`, `**/*.sql` | pgbouncer, supavisor, RLS, transaction, query plan, explain analyze, sql, timestamptz, ilike, jsonb, pg_trgm |
| database → sqlite ref | `**/*.sqlite`, `**/*.sqlite3` | sqlite, better-sqlite3 |

> Load `<SKILLS>/database/SKILL.md` for PostgreSQL schema work, migrations, query tuning, and Redis/Valkey configuration or caching changes.
> Load `<SKILLS>/database/refs/migrations.md` for a migration on a live table (locks, `CONCURRENTLY`, `NOT VALID`, defaults, partitions) or an expand-contract rename.
> Load `<SKILLS>/database/refs/tooling.md` when setting up or running Squawk on migration files.
> Load `<SKILLS>/database/refs/postgresql.md` for pooling, RLS outside Supabase, dynamic SQL, TLS, `ILIKE`/`jsonb` indexing, or PG17/18/19 features.
> Load `<SKILLS>/database/refs/sqlite.md` for SQLite: table rebuilds, write locks and D1. On a SQLite task `cook_route.py` loads it in place of the PostgreSQL files.
