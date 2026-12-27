# HTTP services and JSON
Read when the project serves HTTP. Status codes, pagination, retries and webhooks are in cook's API design and integrations rules; this file covers how Go gets them wrong.

1. **`return` right after writing an error response.** `http.Error` does not stop the handler: the code below it still runs, and may do the work you just refused.
2. **Route with the standard `http.ServeMux`: `mux.HandleFunc("GET /items/{id}", h)` and `r.PathValue("id")`** (1.22). Add a router only if the project already uses one.
3. **Set server timeouts.** Build an `http.Server` with `ReadHeaderTimeout`, `ReadTimeout` and `IdleTimeout`; `http.ListenAndServe` has none. Set `WriteTimeout` too, except on routes that stream.
4. **Limit every request body** with `http.MaxBytesReader(w, r.Body, n)` before reading it, and answer 413 when the error is an `*http.MaxBytesError`.
5. **Reject JSON you did not expect.** `encoding/json` keeps the last of two duplicate keys, ignores letter case, and ignores anything after the first value. Call `dec.DisallowUnknownFields()`, then check that a second `Decode` returns `io.EOF`. In new code on 1.27+, use `encoding/json/v2`, which rejects duplicates and trailing data by itself, with `json.RejectUnknownMembers(true)`.
6. **Never swap `encoding/json` for v2 in an existing API without comparing the output.** A nil slice becomes `[]` instead of `null`, and `omitempty` keeps `0` and `false`.
7. **Decode IDs into a typed struct, never `map[string]any`.** Numbers there become floats, and IDs above 2^53 change.
8. **Write separate request and response structs.** Never decode into, or return, a database model: a client could set fields it should not, or read ones it should not.
9. **Work that outlives the request must not use `r.Context()`**, which is cancelled when the handler returns. Use `context.WithoutCancel(r.Context())` with its own deadline, and wait for that work at shutdown. If losing it matters, put it in a queue.
10. **Shut down in order.** Catch the signal with `signal.NotifyContext`, call `srv.Shutdown` with a deadline and a fresh context, and make `main` wait for it before closing the database. `Shutdown` does not wait for WebSockets.
11. **Protect cookie sessions with `http.NewCrossOriginProtection()`** (1.25) around the mux. It rejects cross-site writes from browsers.
12. **Never trust these shortcuts:** `template.HTML` on user input, `jwt.ParseUnverified` to authenticate, `ReverseProxy.Director` (use `Rewrite`), or a CORS wildcard with credentials.
13. **Test handlers with `httptest.NewRecorder`, and whole servers with `httptest.NewServer`** or, on 1.27+, `httptest.NewTestServer`, which uses no real network.
