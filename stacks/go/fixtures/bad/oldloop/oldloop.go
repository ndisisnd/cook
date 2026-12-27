// expect: lint modernize

// Package oldloop is a cook go stack bad fixture.
package oldloop

// Has reports whether want is in list.
func Has(list []string, want string) bool {
	for _, v := range list {
		if v == want {
			return true
		}
	}
	return false
}
