// expect: uses + hits

// Package corswildcardcredentials is a cook go stack candidate fixture.
package corswildcardcredentials

import "github.com/rs/cors"

// Handler allows every origin, with cookies.
var Handler = cors.New(cors.Options{AllowedOrigins: []string{"*"}, AllowCredentials: true})
