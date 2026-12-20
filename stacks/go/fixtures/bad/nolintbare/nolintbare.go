// expect: lint nolintlint

// Package nolintbare is a cook go stack bad fixture.
package nolintbare

import "os"

// Remove deletes a file and ignores the error.
func Remove(path string) {
	os.Remove(path) //nolint
}
