---
name: cook-rust
description: How to check, silence and add things in this Rust project, where the cook rust stack is installed. The coding rules themselves are in cook's rust shelf.
targets: "Rust 1.85+ (written against 1.101) · cook stack: Clippy, rustfmt, ast-grep 0.51, cargo-deny 0.22"
last_reviewed: 2026-12-27
---
# Rust checks in this project

- **After each edit** the formatting of that file and the security floor in `.cook/rust/` run. Fix formatting with `cargo fmt`.
- **At the end of a turn** Clippy runs on every crate and target. It also compiles, so skip `cargo check`. The first run can take minutes: a time-out is not a pass.
- **Tests do not run by themselves.** Run `cargo test --workspace`.
- **After changing a dependency** run `cargo deny check advisories bans sources`. Fix a finding by upgrading, never by hiding it.

## Rules

1. **Fix the code, never the settings.** `clippy.toml`, `rustfmt.toml`, `deny.toml`, `.cargo/` and `Cargo.lock` are protected. You may edit `Cargo.toml`, but not lower a level in its lint tables.
2. **Silence a lint on the smallest item only, with a reason:** `#[expect(clippy::unwrap_used, reason = "checked two lines above")]`. Use `#[allow(..., reason = "...")]` where the lint fires on some systems only. Never write `#![allow(...)]`. A new crate in a workspace needs `[lints]` with `workspace = true`, or it is not held to these lints.
3. **Replace `unwrap()` with an error, not with `expect()`.** Use `?`, or `let ... else`. `expect` is for what cannot fail, or for start-up, with a message that says why.
4. **Do not get past a lint by hiding the failure**: no `.ok()`, no `unwrap_or_default()`, no `let _ =` on a `Result`. Return or log it.
5. **Use `try_from` instead of `as`** when a number may not fit, and `.get(..n)` instead of `&s[..n]` for text.
6. **Add a crate with `cargo add <name>`**, after checking its exact name and owner. Update one with `cargo update <name>`. Releases younger than 7 days are held back on purpose; ask the user before overriding that.
7. **Never add `#[ignore]` or weaken an assertion to make a test pass.**
