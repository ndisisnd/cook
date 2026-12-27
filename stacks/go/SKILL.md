---
name: cook-go
description: Rules the cook go stack's go vet, golangci-lint and ast-grep floor cannot check. Use when writing, reviewing or testing Go in a project that uses the cook go stack.
targets: "Go 1.26+ (written against 1.27) · golangci-lint 2.13+ · ast-grep 0.51 · govulncheck 1.11"
last_reviewed: 2026-12-27
---
# cook go stack
`typecheck` (`go vet`), `lint` (golangci-lint, which also checks gofmt and goimports) and the security floor already enforce the mechanical rules, and each message says the fix. Fix the code. Never loosen the config: `go.mod`, `go.sum`, `.golangci.yml` and `.cook/` are protected.
If a check must be silenced, do it on one line, naming the linter and giving a reason: `//nolint:gosec // G204: args are a fixed list`. A bare `//nolint` fails the lint, and `#nosec` has no effect.

## Code
1. **Change dependencies only with `go get <module>@<version>` and `go mod tidy`.** Never edit `go.sum`. Do not raise the `go` line in `go.mod` unless the user asks: it is the oldest Go the project supports.
2. **Pass a `context.Context` as the first argument to anything that does I/O, and pass it on.** Use the `...Context` forms: `http.NewRequestWithContext`, `QueryContext`, `exec.CommandContext`. Never store a context in a struct. Create `context.Background()` only in `main` and at the top of a test.
3. **Wrap errors with what was being done: `fmt.Errorf("load user %d: %w", id, err)`.** Check them with `errors.Is` and `errors.As`. Either handle an error or return it; never log it and return it too.
4. **Every goroutine has an owner that waits for it and a way to stop it.** Use `errgroup.WithContext` (`golang.org/x/sync/errgroup`) or `sync.WaitGroup.Go`, and stop on `ctx.Done()`. The sender closes a channel, never the receiver. No fire-and-forget goroutines in request handlers.
5. **Give every outbound call a timeout.** The floor checks `http.Client` and `http.Server` literals. Nothing checks `http.DefaultClient`, SDK clients, database drivers or `net.Dial`: set a deadline on the context or on the shared client, once.

## HTTP services
6. **Route with the standard `http.ServeMux` patterns: `mux.HandleFunc("GET /items/{id}", h)` and `r.PathValue("id")`.** Add a router only if the project already uses one.
7. **Limit and check every request body.** Wrap it with `http.MaxBytesReader(w, r.Body, n)` before decoding, and reject unknown JSON fields where the API is strict (`dec.DisallowUnknownFields()`).
8. **Read settings and secrets from the environment once, at start-up, into one config struct.** Never log a secret, a token or a whole request. Log with `log/slog` key-value pairs.

## Tests
9. **Write table tests with `t.Run`, and call `t.Parallel()` where the test shares no state.** Use `t.Context()` for the request context and `httptest.NewServer` for HTTP. No real network or database in unit tests: pass in a fake through a small interface.
10. **Run `go test -race ./...` before finishing any change to goroutines, channels or shared state.**
11. **Before finishing a dependency change, run `audit` (govulncheck).** It needs the network the first time. Fix a reported vulnerability by upgrading the module, never by hiding the finding.
