# database: Minor rules archived in v1.6.0

These rules were rated **Minor** (correct, but rare or style-only) in the v1.6.0
review and removed from the shipped shelf (decision F1). They are kept here,
unshipped, so any of them can be restored. Each line is the original rule text,
grouped by the file it came from, with its line number in the pre-v1.6.0 file.

Source: `workspace/improve/v1.6.0/drops/*.json`, approved entries with reason `minor`. Rules: 26.

## `standards/database/SKILL.md`

- Project only the columns you need; no `SELECT *` in application queries.  <!-- L30 -->
- Prefer hashes for field-addressable objects over large JSON blobs.  <!-- L39 -->

## `standards/database/refs/postgresql-anti-patterns.md`

- **Don't use quoted or mixed-case identifiers**:  <!-- L29 -->
- **Why?** Postgres folds unquoted identifiers to lowercase; `"UserTable"` then needs quoting forever.  <!-- L30 -->
- **Do:** Use `snake_case` for everything.  <!-- L31 -->
- **Don't disable or ignore autovacuum**:  <!-- L41 -->
- **Why?** Table bloat degrades performance; unchecked, transaction ID wraparound forces the database read-only.  <!-- L42 -->
- **Do:** Keep autovacuum on; tune per table (`ALTER TABLE ... SET (autovacuum_vacuum_scale_factor = 0.01)`) for large, high-churn tables.  <!-- L43 -->
- **Don't use `LOCK TABLE`**:  <!-- L53 -->
- **Why?** Serializes all access to the table.  <!-- L54 -->
- **Do:** Use row-level locks or transaction-scoped advisory locks (`pg_advisory_xact_lock`).  <!-- L55 -->

## `standards/database/refs/postgresql-best-practices.md`

- Postgres uses one process per connection; put a pooler in front of high-concurrency or serverless apps.  <!-- L14 -->
- **Isolation**: Read Committed (default) per statement; Repeatable Read for consistent reports; Serializable needs retry logic on serialization failures.  <!-- L44 -->
- **Deadlocks**: Lock rows in a consistent order; keep transactions short.  <!-- L45 -->
- **Queues**: `SELECT ... FOR UPDATE SKIP LOCKED` for work queues.  <!-- L46 -->

## `standards/database/refs/postgresql-checklist.md`

- [ ] **SARGable**: Predicates are index-friendly; no leading-wildcard `LIKE '%term'` without `pg_trgm`.  <!-- L17 -->
- [ ] **No `SELECT *`**: Explicit column selection.  <!-- L18 -->
- [ ] **Revertible**: A down-migration or documented roll-forward exists.  <!-- L35 -->
- [ ] **Deadlock safety**: Multi-row updates lock rows in a consistent order (e.g., by `id`).  <!-- L40 -->

## `standards/database/refs/redis-best-practices.md`

- **Stampede protection**: on a hot-key miss, let one caller rebuild (lock key with `SET key val NX PX <ms>`) while others serve stale or wait.  <!-- L12 -->
- **Eviction**: `allkeys-lru` (or `allkeys-lfu`) for pure caches; `volatile-*` only when non-expiring keys must survive.  <!-- L13 -->
- Batch with pipelines or `MGET`/`MSET`; keep batches to hundreds, not hundreds of thousands.  <!-- L21 -->
- **Atomic multi-step logic**: on 7.0+, prefer Redis Functions (`FUNCTION LOAD` + `FCALL`) — persisted and replicated, no `NOSCRIPT` handling. In Cluster, load the library on every primary. `EVAL`/`EVALSHA` remains valid for one-off scripts; handle `NOSCRIPT` by falling back to `EVAL`.  <!-- L22 -->

## `standards/database/refs/redis-checklist.md`

- [ ] **Data types**: Hashes for field-addressable objects instead of whole JSON strings.  <!-- L24 -->
- [ ] **Eviction policy**: `maxmemory` and `maxmemory-policy` match the workload.  <!-- L25 -->

## `standards/database/refs/sql-gotchas.md`

- **Fix**: Use a functional index `CREATE INDEX ... ON table (LOWER(column))` or use the `pg_trgm` extension for GIN/GIST index support on pattern matching.  <!-- L35 -->
