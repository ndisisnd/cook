// Package api serves items over HTTP.
package api

import (
	"encoding/json"
	"net/http"
	"strconv"
)

// Greeter builds a greeting for a name.
type Greeter interface {
	Greet(name string) string
}

// Plain greets with "hello".
type Plain struct{}

// Greet returns a greeting for name.
func (Plain) Greet(name string) string { return "hello, " + name }

// Routes returns the HTTP handler for the API.
func Routes(g Greeter) http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /greet/{name}", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		_ = json.NewEncoder(w).Encode(map[string]string{"message": g.Greet(r.PathValue("name"))})
	})
	mux.HandleFunc("GET /square/{n}", func(w http.ResponseWriter, r *http.Request) {
		n, err := strconv.Atoi(r.PathValue("n"))
		if err != nil {
			http.Error(w, "n must be a whole number", http.StatusBadRequest)
			return
		}
		_ = json.NewEncoder(w).Encode(map[string]int{"square": n * n})
	})
	return mux
}
