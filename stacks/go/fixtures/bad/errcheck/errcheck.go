// expect: lint errcheck

// Package errcheck is a cook go stack bad fixture.
package errcheck

import "os"

// Touch creates an empty marker file.
func Touch() error {
	f, err := os.Create("ready.marker")
	if err != nil {
		return err
	}
	f.Close()
	return nil
}
