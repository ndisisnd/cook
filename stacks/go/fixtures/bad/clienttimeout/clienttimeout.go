// expect: floor http-client-needs-timeout

// Package clienttimeout is a cook go stack bad fixture.
package clienttimeout

import "net/http"

// Client is the shared outbound client.
var Client = &http.Client{Transport: http.DefaultTransport}
