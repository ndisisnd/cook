// expect: typecheck vet + lint govet

// Package printf is a cook go stack bad fixture.
package printf

import "fmt"

// Say prints a count.
func Say() {
	fmt.Printf("%d items\n", "three")
}
