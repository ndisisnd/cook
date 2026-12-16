# nodejs: Minor rules archived in v1.6.0

These rules were rated **Minor** (correct, but rare or style-only) in the v1.6.0
review and removed from the shipped shelf (decision F1). They are kept here,
unshipped, so any of them can be restored. Each line is the original rule text,
grouped by the file it came from, with its line number in the pre-v1.6.0 file.

Source: `workspace/improve/v1.6.0/drops/*.json`, approved entries with reason `minor`. Rules: 17.

## `standards/nodejs/refs/async-errors.md`

- Keep handler code minimal and defensive. Avoid async work that can hang forever unless guarded by the shutdown deadline from `refs/runtime-safety.md`.  <!-- L28 -->

## `standards/nodejs/refs/runtime-safety.md`

- Never reuse request buffers across tenants or users unless ownership and overwrite are explicit.  <!-- L28 -->
- Key rules live in `global/refs/security.md`. Node-specific hardening: run with `--disable-proto=delete` (or `throw` to surface offenders).  <!-- L90 -->

## `standards/nodejs/refs/testing.md`

- Use the repo's runner; with none, `node:test` is the low-dependency default for Node-only packages.  <!-- L8 -->
- Restore mutated globals (`process.env`, timers, `process.cwd()`, singleton loggers) after each test.  <!-- L10 -->
- Test HTTP handlers through the real server adapter or framework harness when behaviour depends on Node request/response semantics.  <!-- L14 -->
- Prefer a real test database/cache for boundary tests when persistence semantics matter; mocks are fine for unit tests and third-party SDK isolation. Database rules live in `standards/database/`.  <!-- L15 -->
- Use ephemeral ports or framework injection. Signal: fixed ports colliding under parallel runs.  <!-- L16 -->
- Fake timers only when the runner supports them cleanly and all scheduled work is flushed. Signal: arbitrary `setTimeout` waits.  <!-- L21 -->
- Cover graceful shutdown for long-lived services: signal handling, readiness failure, connection close, hard deadline.  <!-- L22 -->
- Unit tests never call the public internet; stub the network or inject the client.  <!-- L26 -->
- Filesystem tests use temporary directories, cleaned afterwards; never write into the repo tree.  <!-- L27 -->
- CLI tests assert exit code, stdout/stderr contract, and side effects separately.  <!-- L28 -->

## `standards/nodejs/refs/tooling.md`

- No `console.log` in production request paths; CLIs, migrations, and scripts may write to stdout/stderr.  <!-- L25 -->
- No blocking transports on hot paths. Signal: sync file or network logging during request handling.  <!-- L27 -->
- **Permission model.** Run scripts, build steps, and tools that need limited access with `--permission` plus explicit `--allow-fs-read` / `--allow-fs-write` grants. It limits mistakes by trusted code; it is not a sandbox for untrusted code.  <!-- L31 -->
- **Built-ins.** Use the `node:` prefix for core modules and global `fetch` before adding an HTTP client.  <!-- L33 -->
