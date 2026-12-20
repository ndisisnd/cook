// expect: uses + hits

// Package templateunescapedvariable is a cook go stack candidate fixture.
package templateunescapedvariable

import "html/template"

// Bio renders a user's bio without escaping.
func Bio(bio string) template.HTML {
	return template.HTML(bio)
}
