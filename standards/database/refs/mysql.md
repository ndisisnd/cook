---
last_reviewed: 2026-12-23
---
# MySQL Depth

These rules are for MySQL 8.4 LTS and 9.7 LTS with InnoDB. MariaDB and PlanetScale differ; read their sections at the end first if you use them.

## Critical — Schema changes on live tables

- **End every `ALTER TABLE` on a live table with an explicit algorithm: `ALGORITHM=INSTANT` alone, or `ALGORITHM=INPLACE, LOCK=NONE`.** Without it, MySQL silently falls back to copying the table, which blocks all writes until it finishes. With it, MySQL returns an error instead. Try `INSTANT` first, do not combine it with `LOCK=NONE` (error 1221), and add the clause to SQL that an ORM generated.
- **Plan separately for the changes that cannot run online.** Changing a column type, adding an enforced `CHECK`, and growing a `VARCHAR` past 255 bytes (63 characters in `utf8mb4`) all copy the table. Adding a foreign key copies it too, unless `foreign_key_checks=0`, which skips checking existing rows, so look for orphans yourself. Use expand-contract, or gh-ost or pt-online-schema-change on a large busy table; check their foreign-key limits first.
- **Start each migration with `SET SESSION lock_wait_timeout = 5;` and retry if it fails.** Even an instant `ALTER` waits for open transactions on the table, and every new query on that table, including reads, queues behind it. The default wait is one year.
- **Put one schema change in each migration file, and keep data changes in a separate file.** Every DDL statement commits the open transaction, so `ROLLBACK` undoes nothing and a file that fails halfway stays half applied.
- **Repeat the whole column definition in `MODIFY` and `CHANGE`.** Any attribute you leave out, such as `NOT NULL`, `UNSIGNED`, `DEFAULT` or `COMMENT`, is dropped without a warning. Use `RENAME COLUMN` when only the name changes.

## Critical — Backfills

- **Backfill with `UPDATE ... ORDER BY id LIMIT n`, and exclude rows whose source value is `NULL`.** The Postgres form, `IN (SELECT ... LIMIT n)`, fails with error 1235. Without the `NULL` check the loop either stops early with rows unfilled, or never ends when the driver counts matched rows, as mysql2 does.
- **Run the backfill under `READ COMMITTED`, with each batch as its own transaction.** The default `REPEATABLE READ` keeps a lock on every row the statement scans, not only the rows it changes.

```sql
SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED;
-- autocommit on; repeat until 0 rows are affected
UPDATE orders SET order_status = status
WHERE order_status IS NULL AND status IS NOT NULL
ORDER BY id LIMIT 5000;
```

## Critical — Silent data problems

- **Write each foreign key as a separate `FOREIGN KEY (col) REFERENCES parent (id)` clause that points at a primary or unique key.** On 8.4 an inline `col INT REFERENCES parent (id)` is accepted but creates no constraint and gives no warning. It works from 9.0.
- **Never remove `STRICT_TRANS_TABLES` or `ONLY_FULL_GROUP_BY` from `sql_mode` to make a query pass; fix the query or the data.** Both are on by default. Without strict mode, MySQL cuts long text and clamps numbers, and only warns.

## Major — Transactions

- **On a deadlock (error 1213), run the whole transaction again. On a lock wait timeout (error 1205), issue `ROLLBACK` first, then run it again.** A deadlock rolls back everything, but a 1205 undoes only the failed statement: earlier writes and locks remain, and a later `COMMIT` saves half the work. Cap the retries, and touch rows in the same order everywhere.
- **Expect range updates and locking reads to block inserts into that range.** The default `REPEATABLE READ` locks the gaps between rows. Lock by primary key, or use `READ COMMITTED` for that transaction.

## Major — Queries and indexes

- **Upsert with a row alias, not `VALUES(col)`, which is deprecated.** Avoid upserts on a table with more than one unique key, because the conflict may match a different row from the one you meant.

```sql
INSERT INTO counters (name, hits) VALUES ('home', 1) AS new
ON DUPLICATE KEY UPDATE hits = new.hits;
```

- **Do not write `RETURNING`; MySQL has none.** Use the insert ID the driver returns, or select the row by a key you already know.
- **Give a functional index double parentheses: `CREATE INDEX i ON users ((lower(email)))`.** Building one blocks writes, even in place. MySQL has no partial indexes, so `CREATE INDEX ... WHERE` is a syntax error.

## Major — Types and connections

- **Store instants in `DATETIME(6)` as UTC, and set both the session `time_zone` to `'+00:00'` and the driver's time zone to UTC.** `TIMESTAMP` ends in January 2038. In mysql2, `timezone` defaults to `'local'`, and setting it to `'Z'` does not change what `NOW()` returns.
- **Store UUIDs as `BINARY(16)`, and generate UUIDv7 in the app.** MySQL has no UUID column type, and `UUID()` returns version 1.
- **Use `utf8mb4`, never `utf8`, which still means the three-byte set and rejects emoji.** The default collation ignores case and accents, so `Abc` and `abc` collide in a unique index. Give tokens and other case-sensitive keys a `utf8mb4_bin` or `utf8mb4_0900_as_cs` collation.
- **Turn on `supportBigNumbers` in mysql2 when a `BIGINT` can exceed 2^53.** By default the value is rounded without an error.
- **Create users with `caching_sha2_password`, and never re-enable `mysql_native_password`.** The old plugin is off by default in 8.4 and removed in 9.0, so upgrade the client instead.

## Major — MariaDB

- **Apply the rules on explicit algorithms, `lock_wait_timeout`, one change per migration, retries, `sql_mode`, `utf8mb4` and UTC `DATETIME`.** A named algorithm there is the least efficient one you accept, not an exact choice.
- **Do not copy these from MySQL:** the `AS new` upsert (use `VALUES(col)`), `FOR SHARE`, `utf8mb4_0900_*` collations unless the server lists them, and `->` or `->>` before MariaDB 13.1. MariaDB does have `INSERT ... RETURNING`. Treat error 1020 like a deadlock.

## Major — PlanetScale (MySQL)

- **Ship schema through a development branch and a deploy request, not direct DDL.** With safe migrations on, the production branch rejects DDL, so the algorithm and `lock_wait_timeout` rules do not apply. With Prisma, use `prisma db push` against the development branch instead of `prisma migrate`. Foreign keys must be enabled in the database settings; otherwise set `relationMode = "prisma"` and index the relation columns yourself.
