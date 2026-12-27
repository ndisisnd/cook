// expect: floor tls-insecure-skip-verify + lint gosec:G402

// Package nosecbare is a cook go stack bad fixture.
package nosecbare

import "crypto/tls"

// Config returns the TLS settings for outbound calls.
func Config() *tls.Config {
	return &tls.Config{MinVersion: tls.VersionTLS12, InsecureSkipVerify: true} // #nosec
}
