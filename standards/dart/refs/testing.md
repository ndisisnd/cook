---
last_reviewed: 2026-12-16
---

# Dart Testing

Unit-test rules for Dart and Flutter code. Widget, bloc and golden tests live in `flutter/refs/testing.md`.

## Major — Mocks and test isolation

- **Use `mocktail` for new mocks, not `mockito` with `@GenerateMocks`.**
- **Prefer explicit argument values in `when` and `verify`.** Use broad `any()` or `any(named: 'id')` only when a test cannot name the value, and register a fallback with `registerFallbackValue` in `setUpAll` for custom argument types. Never pass a matcher such as `isA<String>()` as the argument itself, which does not compile; write `any(that: isA<String>())`.
- **Never wait in a test with `Future.delayed` or `sleep`.** Control time with `fake_async` (`async.elapse(...)`).
- **Reset shared mutable state in `setUp`**, so no test depends on what an earlier test left behind.
