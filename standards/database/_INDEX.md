<!-- Hand-maintained routing index. Keep in sync with SKILL.md frontmatter. -->
# database Skills Index

## File Match (auto-check against the file you are editing)

| Skill | File pattern | Keywords |
| ----- | ------------ | -------- |
| **database** | `**/*.entity.ts`, `prisma/schema.prisma`, `prisma/migrations/*/migration.sql`, `**/migrations/*.sql`, `drizzle.config.ts`, `drizzle/**/*.sql`, `**/redis.config.ts` | postgres, postgresql, mysql, mariadb, prisma, TypeOrmModule, PrismaService, PostgresModule, redis, ttl, eviction |
| database → migrations ref | `prisma/migrations/*/migration.sql`, `**/migrations/*.sql`, `drizzle/**/*.sql` | schema migration, db migration, database migration, sql migration, alter table, create index, add index |
| database → tooling ref | `.squawk.toml` | |
| database → postgresql ref | `**/*.entity.ts`, `prisma/schema.prisma`, `**/*.sql` | pgbouncer, supavisor, RLS, transaction, query plan, explain analyze, sql, timestamptz, ilike, jsonb, pg_trgm |
| database → mysql ref | `**/my.cnf` | mysql, mysql2, mariadb, innodb |
| database → sqlite ref | `**/*.sqlite`, `**/*.sqlite3` | sqlite, better-sqlite3, libsql |

> Load `<SKILLS>/database/SKILL.md` for schema work, migrations and query tuning on any relational engine, and for Redis/Valkey configuration or caching changes. Its rules hold for every engine.
> Load `<SKILLS>/database/refs/migrations.md` for an expand-contract change on a live table.
> Load `<SKILLS>/database/refs/postgresql.md` for every PostgreSQL task: `CONCURRENTLY`, `NOT VALID`, partitions, roles, pooling, RLS outside Supabase, types, TLS, `ILIKE`/`jsonb` indexing, or PG17/18/19 features.
> Load `<SKILLS>/database/refs/tooling.md` when setting up or running Squawk on PostgreSQL migration files.
> Load `<SKILLS>/database/refs/mysql.md` for every MySQL task. It also says which rules hold on MariaDB and PlanetScale.
> Load `<SKILLS>/database/refs/sqlite.md` for every server-side SQLite task: table rebuilds, write locks, connection settings, backups and D1.
> The engine decides which of these load: `cook_route.py` (`db_engines`) reads the task text, touched SQL, ORM config, connection URL, container image and driver package, adds that engine's file and leaves the others out. When nothing names an engine, no engine file loads and the envelope says `engine_unknown`.
