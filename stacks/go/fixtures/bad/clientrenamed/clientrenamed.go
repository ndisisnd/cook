// expect: floor http-client-needs-timeout

// Package clientrenamed is a cook go stack bad fixture.
package clientrenamed

import h "net/http"

// Client is the shared outbound client.
var Client h.Client
