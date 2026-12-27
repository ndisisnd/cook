---
name: cook-go
description: Go rules for writing, reviewing and testing code. Where the cook go stack is installed, its config also enforces the mechanical ones.
targets: "Go 1.26+ (written against 1.27) · cook stack: golangci-lint 2.13+, ast-grep 0.51, govulncheck 1.11"
last_reviewed: 2026-12-27
---
# Go
Run the project's vet, lint and test commands (cook stack: `typecheck`, `lint`, `test`; otherwise `go vet ./...`, `gofmt -l .` and `go test ./...`) and fix the code they flag. Never loosen lint config to make a check pass. The cook stack also protects `go.mod`, `go.sum`, `.golangci.yml` and `.cook/`.
Silence a check on one line only, naming the linter and the reason: `//nolint:gosec // G204: args are a fixed list`. Never use a bare `//nolint` or `#nosec`, and never write a `// Code generated` line by hand: linters skip the whole file.

## Read a ref when the project uses its library
- `refs/http.md`: HTTP servers and handlers (`net/http`, chi, gin, echo, fiber) and JSON bodies.
- `refs/sql.md`: `database/sql`, pgx, sqlx or GORM.

## Code
1. **Read the `go` line in `go.mod` before using a newer feature.** It is the oldest Go the project supports. Do not raise it unless the user asks. Versions below say when a feature arrived.
2. **Change dependencies only with `go get <module>@<version>` and `go mod tidy`.** Never edit `go.sum` by hand, and check that the diff touches only the lines you meant. After a change, run `govulncheck ./...` (cook stack: `audit`), and fix a finding by upgrading the module, never by hiding it.
3. **Pass a `context.Context` as the first argument to anything that does I/O, and pass it on.** Use the `...Context` forms: `http.NewRequestWithContext`, `QueryContext`, `exec.CommandContext`. Never store a context in a struct. Create `context.Background()` only in `main` and in clean-up that must outlive a cancelled context. Context values carry request data such as a trace or user ID, under a private key type; real inputs are parameters.
4. **Handle an error once: return it or log it, never both.** Wrap it with what was being done: `fmt.Errorf("load user %d: %w", id, err)`. Check with `errors.Is` and `errors.AsType[*MyErr](err)` (1.26; `errors.As` before). `%w` makes the inner error part of your API; use `%v` where it should stay private.
5. **Return a plain `nil` for "no error", and declare the result as `error`.** A nil `*MyErr` returned as an `error` is not equal to nil, so the caller sees a failure that did not happen.
6. **Copy a slice or map before you store it or return it from shared state.** Use `slices.Clone` and `maps.Clone`. Two `append` calls on the same part of a slice can overwrite each other: `slices.Clip` it first.
7. **Give every outbound call a deadline.** `http.DefaultClient`, SDK clients, database drivers and `net.Dial` have none, and linters rarely notice. Set `Timeout` on one shared `http.Client`, or, for a stream, where `Timeout` would cut off the body, `ResponseHeaderTimeout` on its transport and a context deadline.
8. **Close what you open, and check `Close` on a file you wrote**, because a failed write can surface only there. Do not `defer` inside a long loop: move the body to a function, or everything stays open until the end.
9. **Open files named by a user through `os.OpenRoot`** (1.24), not `filepath.Join` and a check. It also refuses `..` and symlinks that lead out of the folder.
10. **Return concrete types, and define a small interface where it is used.** Do not add an interface for a single implementation, or generics for a single type.
11. **Read settings and secrets once, at start-up, into one config struct.** Never log a secret, a token or a whole request. Log with `log/slog` key-value pairs.
12. **Exit only in `main`.** Put the program in `run() error`: `os.Exit` and `log.Fatal` skip every deferred clean-up. Print results to stdout and messages to stderr.
13. **Start with one flat package.** Use `internal/` for private packages and `cmd/<name>/` for several programs. Do not create `pkg/`, `utils` or empty layers.

## Goroutines
14. **Every goroutine has an owner that waits for it, and a way to stop it.** Use `sync.WaitGroup.Go` (1.25), or `errgroup.WithContext` when the first error should cancel the rest. Select on `ctx.Done()`, or give a result channel room for its sender: an early return otherwise leaves the sender blocked forever. The sender closes a channel, never the receiver.
15. **Protect every shared map and field with a mutex.** A concurrent map write ends the program. Prefer plain functions that finish their work, and let the caller add concurrency.
16. **Recover inside a goroutine that runs work for others, or make sure it cannot panic.** A panic there ends the whole program: the HTTP server recovers only its own handler goroutine.

## Tests
17. **Write table tests with `t.Run`, and call `t.Parallel()` where the test shares no state.** Use `t.Context()` (1.24), except in `t.Cleanup`, where it is already cancelled. Use no real network or database in unit tests: pass in a fake through a small interface.
18. **Run `go test -race ./...` before finishing any change to goroutines, channels or shared state.** Ordinary tests can pass with a race in them.
19. **Test time and concurrency with `testing/synctest` (1.25), never real sleeps.** Its clock is instant, and it fails when a goroutine is left behind.
20. **Say which files your checks skipped.** Files behind a `//go:build` tag are checked only when you pass that tag.

## Write current Go
| Instead of | Write | Since |
|---|---|---|
| `x := v; p := &x`, `ptr()` helpers | `new(v)` | 1.26 |
| `wg.Add(1); go func() { defer wg.Done(); … }()` | `wg.Go(func() { … })` | 1.25 |
| `for i := 0; i < b.N; i++` | `for b.Loop()` | 1.24 |
| `omitempty` on a time or struct | `omitzero` | 1.24 |
| `tools.go` | a `tool` line in `go.mod` | 1.24 |
| `x := x` in a loop | nothing: each turn has its own variable | 1.22 |
| `sort.Slice`, `interface{}` | `slices.SortFunc`, `any` | 1.21, 1.18 |
| `logrus`, `pkg/errors`, `golang/mock` in new code | `log/slog`, `fmt.Errorf` with `%w`, a small fake or `go.uber.org/mock` | |
| `google/uuid` in new code | `uuid` | 1.27 |
