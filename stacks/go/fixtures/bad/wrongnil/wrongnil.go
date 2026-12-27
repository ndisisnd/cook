// expect: lint nilnesserr

// Package wrongnil is a cook go stack bad fixture.
package wrongnil

import "os"

// Check reports whether both files exist.
func Check(a, b string) error {
	_, err := os.Stat(a)
	if err != nil {
		return err
	}
	_, err2 := os.Stat(b)
	if err2 != nil {
		return err
	}
	return nil
}
