---
last_reviewed: 2026-12-27
---
# Kotlin tests

Read this when you write or change Kotlin tests.

## Critical — Coroutine tests

- **Wrap a test that calls suspend code in `runTest`, never `runBlocking`.** It skips delays, and it reports errors from the coroutines it started. Write `fun name() = runTest { }` with nothing after it, because on JavaScript a result that is not returned hides failures.
- **Share one scheduler.** Pass `StandardTestDispatcher(testScheduler)` to the class under test, because two schedulers have two clocks. Code that uses `Dispatchers.Main` needs `Dispatchers.setMain` before each test and `resetMain` after it.
- **Start work that never ends, such as collecting a `StateFlow`, in `backgroundScope`.** Otherwise `runTest` waits for it and fails. Call `runCurrent()` after starting it, because `advanceUntilIdle()` does not wait for background work.
- **Move time with `advanceUntilIdle()` or `advanceTimeBy()`, never `Thread.sleep`.** Add `runCurrent()` for a task due exactly at the new time.

## Major — Style

- **Use the test framework and assertion library that the project has.** With none, use `kotlin.test` on JUnit. Do not mix styles.
- **Prefer a small hand-written fake to a mock.** If the project uses MockK, use `coEvery` and `coVerify` for suspend functions.
- **Test a `StateFlow` by its value, and a stream of values with Turbine if the project has it.** Fast updates may be merged, so do not expect every step in between.
- **Never add `@Ignore` or `@Disabled` to make a run pass.**
