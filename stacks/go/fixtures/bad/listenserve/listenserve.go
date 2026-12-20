// expect: floor http-serve-no-timeouts + lint gosec:G114

// Package listenserve is a cook go stack bad fixture.
package listenserve

import "net/http"

// Serve starts the HTTP server.
func Serve(h http.Handler) error {
	return http.ListenAndServe(":8080", h)
}
