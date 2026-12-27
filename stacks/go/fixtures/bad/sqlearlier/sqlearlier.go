// expect: floor sql-string-building + lint gosec:G202

// Package sqlearlier is a cook go stack bad fixture.
package sqlearlier

import (
	"context"
	"database/sql"
)

// Remove deletes one row.
func Remove(ctx context.Context, db *sql.DB, id string) error {
	q := "DELETE FROM items WHERE id = " + id
	_, err := db.ExecContext(ctx, q)
	return err
}
