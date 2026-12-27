# Databases
Read when the project uses `database/sql`, pgx, sqlx or GORM. Schema, index and migration rules are in cook's database rules.

1. **Keep queries constant and pass values as arguments:** `db.QueryContext(ctx, "SELECT name FROM users WHERE id = $1", id)`. Placeholders are `$1` in Postgres and `?` in MySQL and SQLite. A table or column name cannot be a placeholder: pick it from a fixed map. For a list in Postgres, use `= ANY($1)`.
2. **Inside a transaction, use only `tx`.** A stray `db.` call runs outside the transaction, and can deadlock when the pool has no free connection.
3. **Write every transaction in this shape.** `Rollback` after a successful `Commit` does nothing, and `Commit` can fail.

```go
tx, err := db.BeginTx(ctx, nil)
if err != nil {
	return fmt.Errorf("begin: %w", err)
}
defer tx.Rollback() //nolint:errcheck // no effect after Commit
// ... only tx.ExecContext and tx.QueryContext here ...
if err := tx.Commit(); err != nil {
	return fmt.Errorf("commit: %w", err)
}
```

4. **Never call another service while a transaction is open.** It holds locks and a connection for as long as that service takes.
5. **Open one `*sql.DB` for the whole program, and set its limits.** `sql.Open` creates a pool and does not connect: call `PingContext` at start-up. The default has no maximum of open connections, so set `SetMaxOpenConns`, `SetMaxIdleConns` and `SetConnMaxLifetime` to fit the database.
6. **After `QueryContext`, `defer rows.Close()`, and check `rows.Err()` after the loop.** A loop that stopped on an error otherwise looks like a complete result. Finish or close the rows before the next query on the same `tx`.
7. **Treat `sql.ErrNoRows` as "not found", not as a failure.** Check with `errors.Is` and map it to your own error. pgx has `pgx.ErrNoRows`.
8. **Scan nullable columns into `sql.Null[T]` (1.22) or a pointer.** Scanning NULL into a plain `string` fails, and only on the rows that have one.
9. **Check `RowsAffected` when an update must hit a row**, and put the owner or tenant ID in the `WHERE` clause.
