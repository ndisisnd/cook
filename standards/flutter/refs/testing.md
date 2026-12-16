---
last_reviewed: 2026-12-16
---

# Flutter Testing

Widget, bloc and golden tests. Unit-test rules (mocktail, `fake_async`) live in `dart/refs/testing.md`. Use the project's existing test helpers (wrappers, robots, shared mocks) when it has them, and do not invent new ones.

## Major — Widget and bloc tests

- **Always stub the `state` of a mocked bloc in `setUp`** with `when(() => bloc.state).thenReturn(...)`; `MockBloc` stubs only `stream`, to an empty stream. To drive state changes, use `whenListen(bloc, Stream.fromIterable([...]), initialState: ...)`, which stubs `state` and `stream` together. An unstubbed state fails with a null error.
- **Use `pump()` to advance one frame, and `pumpAndSettle()` only when every animation ends.** `pumpAndSettle()` hangs until it times out on an infinite animation such as a `CircularProgressIndicator`; for loading states, pump frames manually with `pump(duration)`.
- **Resize the test surface with both `tester.view.physicalSize` and `tester.view.devicePixelRatio`, and call `addTearDown(tester.view.reset)`.** The default 800×600 surface causes overflow errors, and an unreset size leaks into later tests.

## Major — Golden tests

- **Generate and compare golden images on one pinned platform** (usually the CI's Linux image) with the app's fonts loaded, because rendering differs between operating systems. Update them with `flutter test --update-goldens` only on purpose, and review the image diff.
