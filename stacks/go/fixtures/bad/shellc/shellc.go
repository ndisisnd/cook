// expect: floor exec-shell-c + lint gosec:G204

// Package shellc is a cook go stack bad fixture.
package shellc

import (
	"context"
	"os/exec"
)

// List lists a folder.
func List(ctx context.Context, dir string) ([]byte, error) {
	return exec.CommandContext(ctx, "sh", "-c", "ls "+dir).Output()
}
