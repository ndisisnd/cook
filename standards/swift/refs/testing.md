---
last_reviewed: 2026-12-16
---

# Swift Testing

UI automation and device-matrix rules live in the iOS and macOS shelves.

## Major — Framework choice

- **Use Swift Testing for new code:** unit, integration, async and parameterized tests.
- **Keep XCTest for UI automation (`XCUIApplication`), performance tests (`measure { }`, `XCTMetric`), which Swift Testing does not support,** and large existing XCTest suites where migration does not pay off yet.
- **Set the XCTest interop mode to `complete` or `strict`** (ST-0021, Swift 6.4) so an `XCTAssert…` inside `@Test`, or an `#expect` inside `XCTestCase`, fails the test. `complete` is the default for tools-version 6.4+ packages; older ones get `limited`, which only warns. Set it in the Xcode Test Plan or with `SWIFT_TESTING_XCTEST_INTEROP_MODE`.

## Major — Writing tests

- **A `@Suite` gets a fresh instance per test.** Set up in `init`; only a `class` or `actor` suite has `deinit`, so a `struct` suite tears down with a scoped helper or trait.
- **Use `confirmation()` for callback and event assertions instead of `XCTestExpectation`;** the event must fire before the closure returns.
- **Pair parameterized inputs with `zip`;** two bare collections in `arguments:` test the cross product.
- **Use exit tests (`#expect(processExitsWith:)`) for `fatalError` and `precondition` paths.** They run on macOS, Linux and Windows, not on iOS, tvOS, watchOS or visionOS.
- **Depend on protocols at seams (network, persistence, current date) and inject fakes through the initializer.** For time, inject a stdlib `Clock` (`some Clock<Duration>`) instead of calling `Task.sleep` or reading wall time directly, use swift-clocks test clocks only if it is already a dependency, and never name your own seam `Clock`.
- **Set snapshot record mode to `.never` on CI** so a missing reference fails instead of re-recording.
