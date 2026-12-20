// expect: lint errorlint

// Package errorcompare is a cook go stack bad fixture.
package errorcompare

import (
	"errors"
	"io"
)

// AtEnd reports whether err is the end of input.
func AtEnd(err error) bool {
	return err == io.EOF
}

var _ = errors.New
