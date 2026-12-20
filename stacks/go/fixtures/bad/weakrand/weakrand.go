// expect: lint gosec:G404

// Package weakrand is a cook go stack bad fixture.
package weakrand

import (
	"math/rand/v2"
	"strconv"
)

// Token returns a session token.
func Token() string {
	return strconv.FormatUint(rand.Uint64(), 36)
}
