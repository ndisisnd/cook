// expect: floor sql-string-building

// Package sqlformat is a cook go stack bad fixture.
package sqlformat

import (
	"context"
	"database/sql"
	"fmt"
)

// Find looks a user up by name.
func Find(ctx context.Context, db *sql.DB, name string) error {
	row := db.QueryRowContext(ctx, fmt.Sprintf("SELECT id FROM users WHERE name = '%s'", name))
	var id int64
	return row.Scan(&id)
}
