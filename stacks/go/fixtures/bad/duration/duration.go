// expect: lint durationcheck

// Package duration is a cook go stack bad fixture.
package duration

import "time"

// Wait returns the wait for n.
func Wait(n time.Duration) time.Duration {
	return n * time.Second
}
