---
name: rust
description: Rust standards for applications, services, command-line tools and libraries. Use when writing or reviewing .rs files or Cargo.toml — errors and panics, input checks, secrets, ownership, dependencies, async tasks, unsafe code and public crate APIs.
metadata:
  targets: "Rust 1.101 · edition 2024 · tokio 1.55 · axum 0.8 · sqlx 0.9 · reqwest 0.13"
  last_reviewed: 2026-12-27
  triggers:
    files:
      - '**/*.rs'
      - '**/Cargo.toml'
    keywords:
      - rust
      - clippy
      - borrow checker
      - axum
---

# Rust

This shelf covers Rust code of any kind. Tauri's own rules are in the `tauri` shelf, which loads beside this one. Async code, unsafe code and public library APIs each have a ref.

## Tools first

Run `cargo fmt --all --check`, `cargo clippy --workspace --all-targets` and `cargo test --workspace`, and fix every warning in code you touched. Clippy also compiles, so skip `cargo check`. If the project uses nextest, run `cargo test --workspace --doc` as well, because nextest skips doc tests. Read `edition` and `rust-version` in `Cargo.toml` before you use a newer feature, and do not raise them unasked.

## Critical — Failures

- **Do not call `unwrap()` or `expect()` on input, files, network results or parsing.** Return the error with `?`. `expect` is fine in tests, in `build.rs`, for something that cannot fail, and when a service starts without something it needs, with a message that says why. A command-line tool returns the error from `main` instead.
- **Do not turn a failure into a default.** `unwrap_or_default()`, `.ok()`, `let _ = f()` and `if let Ok(x)` without an `else` hide errors. Return the error, or log it and say why carrying on is safe.
- **Use `checked_add` or `try_from` for sizes, money and counts that come from outside, and return an error when they fail.** Use `saturating_add` only where stopping at the maximum is right, such as a retry counter. Plain arithmetic panics in debug builds and silently wraps in release builds, and `as` cuts numbers short without a warning.
- **Do not slice text by byte position.** `&s[..n]` panics in the middle of a character. Use `s.get(..n)` or `s.chars().take(n)`.

## Critical — Untrusted input and secrets

- **Check values while they are parsed**, with a type that cannot hold a bad value: `#[serde(try_from = "RawOrder")]` and a `TryFrom` that returns an error.
- **Add `#[serde(deny_unknown_fields)]` to strict inputs, and limit the size of what you read.** It does not work together with `flatten`.
- **Never derive `Debug` or `Serialize` on a type that holds a plain secret.** Wrap the secret in `secrecy::SecretString`. `#[tracing::instrument]` records every argument, so write `#[instrument(skip_all, fields(...))]`.
- **Bind SQL values, and never build a query with `format!`.** Do not wrap built text in `AssertSqlSafe` to get past sqlx. For dynamic parts use `QueryBuilder`: `push_bind()` for every value, and `push()` only for SQL written in your own code, because it inserts raw text. Pick table and column names from a fixed list.
- **Never run `Command::new("sh").arg("-c")` with outside data, and never turn off certificate checks** (`danger_accept_invalid_certs`, `tls_danger_accept_invalid_certs`).

## Critical — Getting past the compiler

- **Do not add `unsafe`, `static mut` or `unsafe impl Send` to make an error go away.** Use `LazyLock`, `OnceLock`, an atomic or a lock for shared state.
- **Silence a lint only on the smallest item, with a reason:** `#[expect(clippy::too_many_arguments, reason = "matches the C API")]`. Never write a file-wide `#![allow(...)]`, and never lower a level in `[lints]` or `clippy.toml` to pass a check. Use `#[allow(..., reason = "...")]` only when the lint fires on some platforms and not on others.

## Major — Errors and ownership

- **In a library, return your own error type, with `thiserror` if the project uses it.** Never expose `anyhow::Error` there. In an application, `anyhow` is fine: add `.context("reading the config")` at each step.
- **Keep the original error.** `map_err(|_| ...)` throws the cause away. Use `#[from]`, `#[source]` or `.context()`.
- **Before adding `.clone()`, `Arc<Mutex<_>>` or `'static` to please the compiler, try a borrow, a shorter scope or moving the value.** If a clone is right, keep it.
- **Take `&str`, `&[T]` and `&Path` as parameters**, not `&String`, `&Vec<T>` and `&PathBuf`.

## Major — Dependencies and builds

- **Add a crate with `cargo add` after checking its exact name, owner and downloads.** A crate can run code while it builds. Update one crate with `cargo update <name>`, not all of them, and commit `Cargo.lock`. In CI, pass `--locked`.
- **Keep `build.rs` small.** It writes only to `OUT_DIR`, prints `cargo::rerun-if-changed=...`, and never uses the network.

## Major — Command-line tools

- **Return `ExitCode` or `Result` from `main`.** `std::process::exit` skips every destructor, so files may not be flushed.
- **Print results to stdout and messages to stderr.** `println!` panics when the reader closes the pipe, so use `writeln!` for long output and treat a broken pipe as a normal end.

## Major — Tests

- **Put unit tests in `#[cfg(test)] mod tests`, and tests of the public API in `tests/`.** Never add `#[ignore]` or accept a new snapshot to make a run pass: read the difference first.
- **Pass settings in instead of calling `std::env::set_var` in a test.** Under `cargo test`, tests in one file share a process, and the call is `unsafe` in edition 2024.

## Major — Write current Rust

- **Check the version in `Cargo.toml`, then use the form that fits it.**

| Older code | Current code | Since |
|---|---|---|
| `lazy_static!`, `once_cell::sync::Lazy` | `std::sync::LazyLock` | Rust 1.80 |
| `#[allow(...)]` | `#[expect(..., reason = "...")]` | Rust 1.81 |
| `extern "C" { }`, `#[no_mangle]` | `unsafe extern "C" { }`, `#[unsafe(no_mangle)]` | Rust 1.82, required in edition 2024 |
| `rand::thread_rng()`, `gen_range()` | `rand::rng()`, `random_range()` | rand 0.9 |
| `use rand::Rng` for those methods | `use rand::RngExt` | rand 0.10 |
| axum route `"/:id"`, `"/*rest"` | `"/{id}"`, `"/{*rest}"` | axum 0.8 |
| `#[async_trait]` on an axum extractor | a plain `async fn` | axum 0.8 |
| reqwest feature `rustls-tls` | `rustls`, now the default; `query` and `form` are features | reqwest 0.13 |
| sqlx feature `runtime-tokio-native-tls` | `runtime-tokio` plus `tls-rustls` or `tls-native-tls` | sqlx 0.9 |
| `serde_yaml` in new code | a maintained crate, after asking the user | deprecated |
