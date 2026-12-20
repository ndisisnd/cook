// expect: lint noctx

// Package noctx is a cook go stack bad fixture.
package noctx

import (
	"net/http"
	"time"
)

var client = &http.Client{Timeout: 10 * time.Second}

// Status fetches a page and returns its status code.
func Status() (int, error) {
	resp, err := client.Get("https://example.com/health")
	if err != nil {
		return 0, err
	}
	defer func() { _ = resp.Body.Close() }()
	return resp.StatusCode, nil
}
