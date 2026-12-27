// expect: lint gocritic

// Package appendassign is a cook go stack bad fixture.
package appendassign

// Join returns both lists.
func Join(a, b []string) []string {
	c := append(a, b...)
	a = append(c, "end")
	return a
}
