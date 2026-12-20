package api_test

import (
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	"example.com/app/internal/api"
)

func TestRoutes(t *testing.T) {
	t.Parallel()
	srv := httptest.NewServer(api.Routes(api.Plain{}))
	t.Cleanup(srv.Close)
	tests := []struct {
		name, path, want string
		code             int
	}{
		{name: "greet", path: "/greet/ada", want: `"hello, ada"`, code: http.StatusOK},
		{name: "square", path: "/square/7", want: `"square":49`, code: http.StatusOK},
		{name: "bad number", path: "/square/x", want: "whole number", code: http.StatusBadRequest},
	}
	for _, tc := range tests {
		t.Run(tc.name, func(t *testing.T) {
			t.Parallel()
			req, err := http.NewRequestWithContext(t.Context(), http.MethodGet, srv.URL+tc.path, nil)
			if err != nil {
				t.Fatal(err)
			}
			resp, err := srv.Client().Do(req)
			if err != nil {
				t.Fatal(err)
			}
			defer func() { _ = resp.Body.Close() }()
			body, err := io.ReadAll(resp.Body)
			if err != nil {
				t.Fatal(err)
			}
			if resp.StatusCode != tc.code || !strings.Contains(string(body), tc.want) {
				t.Errorf("GET %s = %d %q, want %d containing %q", tc.path, resp.StatusCode, body, tc.code, tc.want)
			}
		})
	}
}
