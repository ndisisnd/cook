---
last_reviewed: 2026-12-23
---
# SQLite Depth

These rules are for SQLite as a server database. The PostgreSQL rules in this shelf do not apply to it. Cloudflare D1 and Turso differ; read their section first if you use them.

## Critical — Rebuilding a table

SQLite rebuilds a table (new table, copy, drop, rename) for any change `ALTER TABLE` cannot make, such as changing a column type.

- **Turn foreign keys off on the connection before the rebuild transaction starts.** Inside a transaction `PRAGMA foreign_keys=OFF` silently does nothing, and dropping the parent table then deletes every `ON DELETE CASCADE` child row, with no error.
- **Use this order, and never rename the old table out of the way first.** Renaming it can make child tables point at the old name.

```sql
PRAGMA foreign_keys=OFF;      -- before BEGIN
BEGIN IMMEDIATE;
CREATE TABLE new_users (...);
INSERT INTO new_users (id, name) SELECT id, name FROM users;
DROP TABLE users;
ALTER TABLE new_users RENAME TO users;
-- recreate indexes, triggers and views
PRAGMA foreign_key_check;     -- any row returned: ROLLBACK
COMMIT;
PRAGMA foreign_keys=ON;
```

- **Read every generated migration that rebuilds a table before running it.** Drizzle writes `PRAGMA foreign_keys=OFF` into the file, but its migrator wraps the file in a transaction, so child rows are deleted (seen on drizzle-orm 0.45, drizzle-kit 0.31). Turn foreign keys off on the connection before calling the migrator, run `PRAGMA foreign_key_check` after it, then turn them on. Back up the database first.

## Critical — Locks

- **Start any transaction that will write with `BEGIN IMMEDIATE`, and set a busy timeout of about 5 seconds.** A plain `BEGIN` that reads, then writes after another connection has written, fails at once with `SQLITE_BUSY`, whatever the timeout. better-sqlite3: `db.transaction(fn).immediate()`. Drizzle: `{ behavior: 'immediate' }`.
- **Prepare all data before the write transaction starts.** Only one connection can write at a time in the whole database, so a slow transaction stalls every other writer.
- **Never pass an async function to better-sqlite3's `db.transaction()`.** Everything after the first `await` runs outside the transaction. Version 13 throws and rolls back the first part, but the code after the `await` still runs.

## Critical — Files and backups

- **Never copy a live database file with `cp`.** In WAL mode, committed data may exist only in the `-wal` file, so the copy can be missing rows or whole tables. Use the driver's backup API, `VACUUM INTO 'backup.db'`, `sqlite3_rsync` (since 3.47) or Litestream.
- **Keep the file on a local disk of the one machine that opens it.** WAL does not work over a network filesystem. Do not share one file between hosts, or keep it on a serverless instance whose disk is thrown away; use a hosted database there.

## Critical — Cloudflare D1 and Turso

- **On D1, use `batch()` for all-or-nothing writes.** D1 rejects `BEGIN`, so the `BEGIN IMMEDIATE` rule does not apply.
- **On D1, save the child rows before you rebuild a parent table.** Foreign keys are always on, so the rebuild order above cannot work, and `PRAGMA defer_foreign_keys=on` does not stop cascades on `DROP TABLE`.
- **On D1, skip the rules on files, backups, WAL, `synchronous` and busy timeouts.** Cloudflare manages these. The `STRICT` and `ALTER TABLE` rules still apply.
- **On Turso Database (the Rust rewrite), check its compatibility page before relying on a SQLite feature.** It is only partly compatible, and one file must not be opened by SQLite and Turso processes at the same time.

## Major — Connection settings

- **Set `foreign_keys=ON` and `busy_timeout=5000` on every new connection, outside any transaction.** Neither is saved in the file, and drivers differ. Python's `sqlite3` leaves foreign keys off. `node:sqlite` has a timeout of 0. better-sqlite3 sets both.
- **Use `journal_mode=WAL` so that readers and the writer do not block each other.** The mode is saved in the file, so set it once.
- **With WAL, set `synchronous=NORMAL` on every connection.** Use `FULL` if losing the last commits in a power cut is unacceptable.
- **With WAL, run SQLite 3.51.3 or later, or a patched 3.50.7 or 3.44.6.** Older versions have a rare bug that corrupts WAL databases. Check `SELECT sqlite_version()` through the driver, because each driver bundles its own copy.

## Major — Schema

- **Create new tables `STRICT` (since 3.37), using only `INT`, `INTEGER`, `REAL`, `TEXT`, `BLOB` and `ANY`.** Without it, an `INT` column accepts text and `VARCHAR(3)` enforces no length. `VARCHAR(n)`, `DATETIME`, `BOOLEAN` and `DECIMAL` are errors in a strict table, so limit length with `CHECK (length(col) <= n)`.
- **Check what `ALTER TABLE` supports in the driver's SQLite version before planning a rebuild.**
  - `ADD COLUMN` cannot be `UNIQUE`, a primary key, or default to `CURRENT_TIMESTAMP`. `NOT NULL` needs a non-null default.
  - A new nullable column can carry a foreign key. Adding one to an existing column needs a rebuild.
  - Adding or removing `NOT NULL` and `CHECK` works from 3.53. Before that it needs a rebuild.
  - `DROP COLUMN` fails while an index uses the column, so drop the index first. A `UNIQUE` column needs a rebuild.
