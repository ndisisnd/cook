// expect: typecheck vet + lint typecheck

// Package compile is a cook go stack bad fixture.
package compile

// Total returns the total.
func Total() int {
	return missing + 1
}
