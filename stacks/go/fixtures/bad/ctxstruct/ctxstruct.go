// expect: lint containedctx

// Package ctxstruct is a cook go stack bad fixture.
package ctxstruct

import "context"

// Job keeps a context for later.
type Job struct {
	Ctx context.Context
}
