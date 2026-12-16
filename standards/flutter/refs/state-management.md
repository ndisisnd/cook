---
last_reviewed: 2026-12-16
---

# Flutter State Management

Rules for BLoC, Cubit and Riverpod. Use the state library the project already has. GetX is for maintaining existing GetX code only; do not introduce it.

## Major — BLoC and Cubit

- **Model states and events as sealed classes** (a Dart 3 `sealed class`, or a Freezed 3 `sealed class` union), so one state is active at a time and impossible combinations such as loading-with-data cannot exist. Use a flat state with a `status` enum only when its fields are truly independent. A plain sealed hierarchy with `Equatable` is a valid choice that needs no code generation.
- **Emit a failure state for errors the user must see.** For background events, call `addError(e, st)` or let the error reach the `BlocObserver`, without emitting an error state.
- **Await async work inside the event handler, and use `emit.forEach` to follow a stream.** Never call `emit` from a `.then()` callback, which can run after the handler has finished.
- **Rebuild with `BlocBuilder` and run side effects (navigation, snackbars, dialogs) in `BlocListener`.** Keep logic out of `BlocBuilder`; it belongs in the bloc.
- **Never hold a direct reference from one bloc to another.** Coordinate through a shared repository stream, or through a `BlocListener` in the UI.
- **Test every state transition with `blocTest`**, asserting the full sequence of emitted states.

## Major — Riverpod 3

- **Generator first: define providers with `@riverpod` annotations in new code**, not manual `Provider` definitions, and do not add legacy `StateNotifierProvider` or `ChangeNotifierProvider` providers.
- **Keep all state models immutable** (`final` fields, Freezed classes or sealed classes).
- **Use `ref.watch` in `build()`, `ref.listen` in `build()` for side effects such as navigation and dialogs, and `ref.read` only in callbacks such as `onPressed`.** Never call `ref.listen` during provider initialisation.
- **Never pass a `BuildContext` into a Notifier or provider.**
- **After each `await` in a Notifier, check `ref.mounted` before reading or setting state**, because the provider may have been disposed while it waited.
