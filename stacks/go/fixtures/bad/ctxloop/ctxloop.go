// expect: lint fatcontext

// Package ctxloop is a cook go stack bad fixture.
package ctxloop

import "context"

type key struct{}

// Tag adds every name to the context.
func Tag(ctx context.Context, names []string) context.Context {
	for _, n := range names {
		ctx = context.WithValue(ctx, key{}, n)
	}
	return ctx
}
