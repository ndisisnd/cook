// expect: floor sql-string-building + lint gosec:G202

// Package sqlconcat is a cook go stack bad fixture.
package sqlconcat

import (
	"context"
	"database/sql"
)

// Remove deletes one row.
func Remove(ctx context.Context, db *sql.DB, id string) error {
	_, err := db.ExecContext(ctx, "DELETE FROM items WHERE id = "+id)
	return err
}
