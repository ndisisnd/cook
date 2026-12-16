---
name: flutter
description: Universal Flutter coding standards. Use when writing or reviewing Flutter app code (a project whose pubspec.yaml depends on flutter) — widgets, lifecycle, security, error handling, state management, navigation, architecture, performance, or testing.
metadata:
  targets: "Flutter 3.50 · Dart 3.14 · flutter_lints 6.0"
  last_reviewed: 2026-12-16
  triggers:
    files:
      - '**/*.dart'
    keywords:
      - Widget
      - StatelessWidget
      - const
      - build
      - Theme
      - SizedBox
      - ListView
---

# Flutter Standards

Rules for Flutter app code: widget lifecycle, secrets, deprecated APIs, errors and building widgets. Dart language rules live in the `dart` shelf, which loads alongside this one.

## Tools first

Run `flutter analyze` and `dart fix --apply`, and fix everything they report before reading on. `flutter_lints` 6 checks `BuildContext` use across async gaps, but the `prefer_const_*` lints must be enabled by hand. The lint config is in `dart/refs/tooling.md`; until that kit ships, the lint-checked rules below stay.

## Critical — Async gaps and widget lifecycle

- **Check `context.mounted` before using a `BuildContext` after an `await`**, and return early when it is false.
- **Check `mounted` before calling `setState` after an `await`.** The widget may have been disposed while it waited, and `setState` then throws.
- **Dispose the controllers, streams and subscriptions a `State` creates in `dispose()`**: `TextEditingController`, `AnimationController`, `ScrollController`, `FocusNode` and `StreamSubscription`. The lints miss most of these.

## Critical — Secrets and tokens

- **Store tokens and PII only in `flutter_secure_storage`, never in `shared_preferences`**, which writes plain text to disk.
- **Never put a secret API key in the app**: not in Dart code, not in `--dart-define` or `--dart-define-from-file` values, and not in a bundled `.env` file. All of them can be read from the compiled app, and `--obfuscate` does not hide them. Keep secrets and sensitive logic on a backend that the app calls with the user's token; only publishable keys belong in the app.

## Critical — Deprecated APIs

Agents still write APIs that Flutter has deprecated. Never write the left column in new code; a version in brackets is when the deprecation began, so check the project's Flutter version first. `dart fix --apply` migrates existing code, except the rows marked "by hand".

| Deprecated | Use instead |
|---|---|
| `WillPopScope` | `PopScope` with `canPop` and `onPopInvokedWithResult` (by hand) |
| `MaterialState`, `MaterialStateProperty` | `WidgetState`, `WidgetStateProperty` |
| `color.withOpacity(0.5)` | `color.withValues(alpha: 0.5)` |
| `Color.value`; `.red`, `.green`, `.blue`, `.opacity` | `toARGB32()`; `.r`, `.g`, `.b`, `.a`, which are doubles from 0 to 1 (by hand) |
| `textScaleFactor`, `MediaQuery.textScaleFactorOf` | `TextScaler`, `MediaQuery.textScalerOf` |
| `ColorScheme` `background`, `onBackground`, `surfaceVariant` | `surface`, `onSurface`, `surfaceContainerHighest` |
| `ButtonBar` | `OverflowBar` |
| `Radio` `groupValue` and `onChanged` (Flutter 3.35) | a `RadioGroup` ancestor (by hand) |
| `package:flutter/material.dart`, `cupertino.dart` (Flutter 3.50) | `package:material_ui`, `package:cupertino_ui`, via `dart fix --apply --code=migrate_design_widgets` |

## Major — Errors

- **Repositories return a sealed `Result` (the pattern in Flutter's architecture guide) and never throw to the UI or the bloc.** Catch `DioException` and other external exceptions in the data (infrastructure) layer only, never rethrow them to the UI, and convert them to typed, domain-specific failures (sealed classes or Freezed unions). Handle the result with an exhaustive `switch` instead of try/catch in the bloc. Never use string failures, and do not add `dartz` `Either`.

```dart
sealed class Result<T> { const Result(); }
final class Ok<T> extends Result<T> { const Ok(this.value); final T value; }
final class Error<T> extends Result<T> { const Error(this.error); final Exception error; }

switch (await repository.fetchOrders()) {
  case Ok(:final value): emit(OrdersLoaded(value));
  case Error(:final error): emit(OrdersFailed(error));
}
```

- **Log errors with stable, low-cardinality message templates**, and pass variable data as metadata or context.

## Major — Building widgets

- **Keep `build()` free of heavy work and side effects**: no network calls, sorting, filtering or parsing. Create the future of a `FutureBuilder` once (in `initState` or the state layer), never inline in `build()`, or every rebuild fires it again.
- **Move CPU-heavy work, such as decoding JSON larger than about 1 MB, off the main isolate: call `Isolate.run(() => parse(data))` for a one-off task.** It takes a closure, and every captured value must be sendable; the one-argument limit applies only to `compute` and `Isolate.spawn`. For continuous background processing, use `Isolate.spawn` with ports, and close the ports and kill worker isolates when they are no longer needed. On the web, `compute` runs on the main thread.
- **Build long lists with `ListView.builder`, never with a `Column` of mapped children, and wrap any scrollable inside a `Column` in `Expanded`.** A `ListView` in a `Column` without a bounded height throws at layout.
- **Give list items a stable `ValueKey` built from their ID.**
- **Mark static widgets `const`, and limit rebuilds of heavy subtrees** with a `buildWhen` predicate on `BlocBuilder` or with `context.select`; never call `setState` at the root of a screen.
- **Use `spacing` on `Row` and `Column` instead of gap widgets between children**, but only on Flutter 3.27 or later (not Flutter 3.10+, as older notes claim).
- **Wrap complex, independently animating subtrees in a `RepaintBoundary`.**
- **Decode network images at display size** with `cacheWidth` and `cacheHeight` (or `memCacheWidth` with `CachedNetworkImage`).
- **Use the project's theme and design tokens for colors, text styles, spacing and radii.** Find them first (`ThemeData`, `ColorScheme`, theme extensions or token classes), and use static token classes directly only when defining the theme itself or when no global theme exists. Never write `Color(0xFF...)`, `Colors.*`, an inline `TextStyle` or magic spacing numbers in UI code, and read text styles from `Theme.of(context).textTheme` so dark mode and text scaling work.
- **In a localized app, never hardcode a user-facing string.** Use the project's translation keys (`refs/localization.md`).
- **Keep server and shared state in the project's state layer** (BLoC, Riverpod or similar), not in `setState`, and do not drive a controller from widget code when a state object owns it.

## Major — Security hardening

- **Mask PII (email, phone, tokens) in all logs, crash reports and analytics events.**
- **Pin certificates only in high-security apps, and pin the SPKI SHA-256 hash with a backup pin**, never a single pin. With Dio, check the pin in `IOHttpClientAdapter.validateCertificate`.
- **Add root and jailbreak detection in financial or other sensitive apps**, as one risk signal, not as a guarantee.
