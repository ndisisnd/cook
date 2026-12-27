---
last_reviewed: 2026-12-27
---
# Public library APIs

Read this for a crate that other people depend on.

## Critical — Changes that break users

- **Run `cargo semver-checks` before a release if it is installed.** It does not find every break, so also read the public changes yourself.
- **Make Cargo features only add things.** Cargo turns on every feature that any user of the crate asks for, so a feature must never remove or change something, and two features must never exclude each other.
- **Treat a dependency's type in your public API as part of your API.** Its next major version is then a breaking change for you. Wrap it unless you accept that. `#[from]` on a public error enum exposes the dependency's error type: keep that error in a private field and return it from `source()`.

## Major — Room to change

- **Keep struct fields private, and add `#[non_exhaustive]` to public error enums from the first release.** Adding it later is itself a breaking change.
- **Seal a trait that outsiders must not implement.** Otherwise a new required method breaks them.
- **Implement `Debug` on public types, and `Clone`, `PartialEq` or `Default` where they make sense.** Users cannot add them.
- **Never start a runtime or install a logger in a library.** Emit `tracing` events and let the application decide.

## Major — Publishing

- **Set `rust-version`, and test with that version in CI.** Raising it can break users, so note it in the changelog.
- **Publish from CI with crates.io trusted publishing, not a stored token.** The first release of a new crate cannot use it, so ask the user to publish that one. Check the contents first with `cargo package --list`. A published version can be yanked but never replaced.
