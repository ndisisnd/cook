---
last_reviewed: 2026-12-23
---
# SQLite Depth

The PostgreSQL rules in this shelf do not apply to SQLite. These two mistakes lose data or fail under load, and neither shows up in a quick test.

## Critical — Rebuilding a table

SQLite rebuilds a table (new table, copy, drop, rename) for any change `ALTER TABLE` cannot make, such as changing a column type.

- **Turn foreign keys off on the connection before the rebuild transaction starts.** Inside a transaction `PRAGMA foreign_keys=OFF` silently does nothing, and dropping the parent table then deletes every `ON DELETE CASCADE` child row, with no error.
- **Use this order, and never rename the old table out of the way first.**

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

## Cloudflare D1

D1 rejects `BEGIN` and keeps foreign keys on. Use `batch()` for all-or-nothing writes. `PRAGMA defer_foreign_keys=on` does not stop cascades on `DROP TABLE`, so save child rows before a rebuild.
