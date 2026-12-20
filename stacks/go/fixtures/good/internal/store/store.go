// Package store reads items from a SQL database.
package store

import (
	"context"
	"database/sql"
	"errors"
	"fmt"
)

// ErrNotFound means no item has the requested id.
var ErrNotFound = errors.New("item not found")

// Item is one stored item.
type Item struct {
	ID   int64
	Name string
}

// Store wraps a database handle.
type Store struct {
	db *sql.DB
}

// New returns a Store that uses db.
func New(db *sql.DB) *Store { return &Store{db: db} }

// Item returns the item with the given id.
func (s *Store) Item(ctx context.Context, id int64) (Item, error) {
	var it Item
	err := s.db.QueryRowContext(ctx, "SELECT id, name FROM items WHERE id = $1", id).Scan(&it.ID, &it.Name)
	if errors.Is(err, sql.ErrNoRows) {
		return Item{}, ErrNotFound
	}
	if err != nil {
		return Item{}, fmt.Errorf("query item %d: %w", id, err)
	}
	return it, nil
}

// Names returns every item name, in id order.
func (s *Store) Names(ctx context.Context) ([]string, error) {
	rows, err := s.db.QueryContext(ctx, "SELECT name FROM items ORDER BY id")
	if err != nil {
		return nil, fmt.Errorf("query names: %w", err)
	}
	defer func() { _ = rows.Close() }()
	var out []string
	for rows.Next() {
		var n string
		if err := rows.Scan(&n); err != nil {
			return nil, fmt.Errorf("scan name: %w", err)
		}
		out = append(out, n)
	}
	if err := rows.Err(); err != nil {
		return nil, fmt.Errorf("read names: %w", err)
	}
	return out, nil
}
