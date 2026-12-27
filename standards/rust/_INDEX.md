<!-- Hand-maintained routing index. Keep in sync with SKILL.md frontmatter. -->
# rust Skills Index

## File Match (auto-check against the file you are editing)

| Skill | File pattern | Keywords |
| ----- | ------------ | -------- |
| **rust** | `**/*.rs`, `**/Cargo.toml`, `**/rust-toolchain.toml`, `**/clippy.toml`, `**/rustfmt.toml`, `**/deny.toml` | rust, rustc, rustfmt, clippy, borrow checker, cargo.toml, cargo build, cargo test, cargo clippy, cargo add, axum, serde, thiserror, anyhow |
| rust → async ref | `content:.await`, `content:async fn`, `content:tokio` | async, tokio, axum, reqwest, spawn, deadlock |
| rust → unsafe-ffi ref | `content:unsafe`, `content:extern "C"`, `content:bindgen` | unsafe, ffi, miri, bindgen, raw pointer |
| rust → library-api ref | `content:#[non_exhaustive]`, `content:missing_docs` | semver, crates.io, public api, publish, library, cargo feature |

> Load `<SKILLS>/rust/SKILL.md` for any `.rs` file or `Cargo.toml`. In a Tauri crate it loads beside `tauri`; Tauri's config and capability files load `tauri` alone.
> Load `<SKILLS>/rust/refs/async.md` for async or tokio code, `<SKILLS>/rust/refs/unsafe-ffi.md` for `unsafe` code and C interfaces, and `<SKILLS>/rust/refs/library-api.md` for a crate that others depend on.
> `rust` is also a colour, so `cook_cache.NOT_RUST_RE` ignores phrases such as "rust-coloured". Never add cargo, crate, trait or tokio as vocabulary aliases: they are everyday words, or a spelling of Tokyo. `sqlx` is also a Go package.
