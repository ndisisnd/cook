// expect: floor http-server-needs-timeouts + lint gosec:G112

// Package servertimeout is a cook go stack bad fixture.
package servertimeout

import "net/http"

// Server builds the HTTP server.
func Server(h http.Handler) *http.Server {
	return &http.Server{Addr: ":8080", Handler: h}
}
