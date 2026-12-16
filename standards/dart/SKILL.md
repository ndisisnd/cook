---
name: dart
description: Dart 3.x language standards and code quality conventions. Use when writing or reviewing any Dart code — null safety, patterns, sealed classes, records, class modifiers, naming, immutability, collections, async, and import organisation.
metadata:
  targets: "Dart 3.14 · lints 6.1 · flutter_lints 6.0"
  last_reviewed: 2026-12-16
  triggers:
    files:
      - '**/*.dart'
    keywords:
      - sealed
      - record
      - switch
      - pattern
      - '!'
      - late
      - async
      - extension
      - naming
      - convention
      - import
      - tear-off
---

# Dart Standards

Dart 3.x language rules for any `.dart` file. Flutter widget, state and app rules live in the `flutter` shelf.

## Tools first

Run `dart analyze` (`flutter analyze` in a Flutter app), `dart format --set-exit-if-changed .` and `dart fix --apply`, and fix everything they report before reading on. Some rules below are lint-checked and stay here until the lint kit ships. Setup: `refs/tooling.md`.

## Critical — Null safety and exhaustive switches

- **Avoid `!`.** Promote a local variable, use a null-check pattern (`if (user case final u?)`), or read a private `final` field instead. Use `!` only for an invariant the analyzer cannot see, such as a framework or external boundary, and document it.
- **Never add a `default` or `_` arm to a `switch` over a `sealed` type or an enum.** List every case, so the compiler reports a newly added subtype or value. A `sealed` class is implicitly abstract, and its direct subtypes must live in the same library for the switch to be exhaustive.
- **Read `environment: sdk` in `pubspec.yaml` before using a feature newer than its lower bound, and never raise the bound as a side effect.** For example, enhanced enums need Dart 2.17+, sealed classes and records need Dart 3.0, and wildcard `_` variables need Dart 3.7+.

## Critical — Errors and futures

- **Never silently discard caught errors or swallow them in an empty `catch`.** Handle them, log them with the stack trace through the project's logger, retry in a documented way, or re-propagate with `rethrow`; never re-throw the caught object with `throw e`.
- **Catch a specific type with `on ExceptionType catch (e)`, never a bare `catch` without `on`**, and never catch `Error` subclasses, which signal bugs.
- **Never silently drop a `Future`.** Await it, or wrap intentional fire-and-forget calls in `unawaited()`.
- **Do not mark a function `async` if it contains no `await`**, because it changes when errors surface and what the function returns. Avoid `async` functions that return `void`, except framework callbacks that require `void`.
- **Cancel every `StreamSubscription` and close every `StreamController` or `Sink` you own.**

## Major — Types and classes

- **No `dynamic`.** Use `Object`, `Object?`, a generic or a typed model; `Map<String, dynamic>` is acceptable only at the JSON boundary.
- **Annotate return and parameter types on all public declarations, and do not annotate initialised local variables.**
- **Type empty collections explicitly**: `<String>[]`, `<String, User>{}`.
- **Use an extension type for IDs and units that must not mix** (`extension type UserId(String value) {}`). A `typedef UserId = String` alias gives no type safety.
- **Prefer `const`, then `final`, then `var`.** Make class members `final` unless they must change, never `var`, and model data classes as immutable types.
- **Do not initialise variables to `null`.**
- **If you override `operator ==`, override `hashCode` too, and do not give mutable classes custom equality.**
- **No top-level mutable state.** Encapsulate it in a class or inject it.
- **Use `.firstOrNull`, `.lastOrNull` and `.elementAtOrNull(i)` for safe indexed access.**
- **Write constructors the short way**: initializing formals (`required this.name`), `;` for an empty body, `this.` only to redirect or avoid shadowing, and never `new` to create an instance. From Dart 3.13, `new` also declares a constructor inside a class body, and `final` or `var` on an ordinary parameter is a compile error.
- **Web code uses `package:web` and `dart:js_interop`**, never `dart:html` (deprecated since Dart 3.7) or the discontinued `package:js`.
