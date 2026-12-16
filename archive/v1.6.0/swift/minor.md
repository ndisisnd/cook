# swift: Minor rules archived in v1.6.0

These rules were rated **Minor** (correct, but rare or style-only) in the v1.6.0
review and removed from the shipped shelf (decision F1). They are kept here,
unshipped, so any of them can be restored. Each line is the original rule text,
grouped by the file it came from, with its line number in the pre-v1.6.0 file.

Source: `workspace/improve/v1.6.0/drops/*.json`, approved entries with reason `minor`. Rules: 38.

## `standards/swift/SKILL.md`

- Domain errors are enums/structs with associated values; user-facing ones are `LocalizedError`.  <!-- L37 -->
- A struct holding a class reference does not have value semantics — enforce COW or don't pretend. COW mechanics → `refs/performance.md`.  <!-- L43 -->
- No stringly-typed APIs (use enums, `Notification.Name`, key paths); no `Any`/`AnyObject` across module boundaries.  <!-- L57 -->
- Least access first: `private` → `internal` → `package` → `public`/`open` (`open` only when external subclassing is a supported contract).  <!-- L61 -->

## `standards/swift/refs/concurrency.md`

- Swift 6.4: `defer` may `await` inside async functions (SE-0493) — use it for async teardown instead of duplicating cleanup on every exit path.  <!-- L19 -->
- Test cancellation explicitly: start the work, cancel it, assert the cancellation path ran.  <!-- L125 -->

## `standards/swift/refs/interop.md`

- Add `@objc` / `dynamic` **only** where the Obj-C runtime genuinely needs it: selector-based APIs (`#selector`, target/action), KVO, Interface Builder outlets/actions. Each one opts out of static dispatch and Swift optimizations.  <!-- L38 -->
- Never blanket-annotate a class `@objcMembers` "just in case" — it exposes and de-optimizes every member.  <!-- L39 -->
- Prefer the block-based `observe(_:options:changeHandler:)` API over manual `observeValue(forKeyPath:...)`.  <!-- L43 -->
- It returns an `NSKeyValueObservation` token — **retain it** (store it on `self`); when the token deallocates, the observation stops. A dropped token silently stops observing.  <!-- L44 -->
- `@objc`/`dynamic`/`@objcMembers` applied where the runtime doesn't require it  <!-- L66 -->

## `standards/swift/refs/language-conventions.md`

- `map`/`compactMap`/`filter` when they read clearly; loops when they don't (or when the body needs `break`/`continue`/`return`). `first(where:)` over `filter {}.first`; `contains(where:)` over `filter {}.count > 0`.  <!-- L16 -->
- Property wrappers only for reusable cross-cutting storage behavior — not as a substitute for a plain computed property. Author a custom `@resultBuilder` only for a genuine declarative DSL, not to avoid an array literal.  <!-- L18 -->

## `standards/swift/refs/memory-management.md`

- Instruments **Leaks** and **Allocations** (Mark Generation) catch abandoned memory and unbounded growth. Profiling workflow → `standards/macos/refs/performance-accessibility.md`.  <!-- L22 -->

## `standards/swift/refs/performance.md`

- Whole-module optimization (`-O` + WMO, the Release default) is what makes cross-file devirtualization and specialization possible — Debug builds keep it off for incremental speed, so don't benchmark in Debug.  <!-- L11 -->
- Every strong-reference copy in a tight loop is a `retain`/`release` pair — real, if small, cost. In a measured hotspot, prefer value types (no ARC), hoist a class reference out of the loop, or use `borrowing`/`consuming` parameter ownership (where available) to avoid redundant retains.  <!-- L15 -->
- Stdlib collections (`Array`, `Dictionary`, `Set`, `String`) are copy-on-write — assignment is a cheap pointer copy, duplicated only on the next mutation of a shared buffer. Don't hand-roll defensive copies of them "to be safe"; implement custom COW (private reference backing + `isKnownUniquelyReferenced`) only for a large custom buffer where copy cost is measured to matter.  <!-- L20 -->
- **Time Profiler** for CPU hotspots; **Hangs** / **Hitches** for main-thread stalls and dropped frames (see also `standards/macos/refs/performance-accessibility.md` for the platform-level beachball workflow).  <!-- L34 -->
- Instrument your own intervals with **`OSSignposter`** — begin/end signposts show up as named regions in Instruments, far more useful than eyeballing the call tree.  <!-- L35 -->
- **MetricKit** (`MXMetricManager`) delivers aggregated CPU, memory, hang, and launch metrics from real user devices — wire it up so you learn about field regressions you can't reproduce locally.  <!-- L36 -->
- Automate **dSYM upload** in CI so field crash/metric reports symbolicate.  <!-- L37 -->
- Benchmarking in Debug (no WMO), then trusting the numbers  <!-- L46 -->

## `standards/swift/refs/testing.md`

- `#expect(condition)` records a failure but **continues** the test — use for assertions where you want to see multiple failures in one run.  <!-- L43 -->
- `#require(expression)` **stops** the test immediately on failure — use for preconditions the rest of the test depends on (typically unwrapping an optional):  <!-- L44 -->
- Tests run in parallel by default (in-process, across suites); apply `.serialized` to a `@Suite` (or a parameterized `@Test`) when shared mutable state (a shared database, a singleton) makes parallel execution unsafe, rather than disabling parallelism project-wide. `.serialized` applies recursively to everything nested in that suite. Treat it as an escape hatch, not a default.  <!-- L83 -->
- Prefer hand-written fakes/stubs (or a struct-of-closures) over a mocking framework with runtime interception — Swift's `final`-by-default classes and value types make protocol-based fakes the idiomatic default. If the codebase already generates mocks, follow it.  <!-- L100 -->
- Coverage: aim 70–90% on logic modules, measured per module; gate PRs on **no-drop**, not an absolute number.  <!-- L106 -->
- Migrate leaf/unit-test files first; leave UI and performance test targets on XCTest.  <!-- L110 -->
- Mechanical mappings: `XCTAssertEqual(a, b)` → `#expect(a == b)`; `XCTAssertNil(x)` → `#expect(x == nil)`; `XCTAssertThrowsError` → `#expect(throws:)`; `XCTUnwrap` → `#require`; `setUp()` → the suite's `init()`; `tearDown()` → `deinit` only when the suite is a `class` or `actor` (a `struct` suite has no `deinit` — use a scoped helper or a test-scoping trait).  <!-- L111 -->
- `#expect` used for a precondition the rest of the test depends on (should be `#require`, so failure stops the test instead of cascading into unrelated failures)  <!-- L118 -->
- Shared mutable fixture state across parallel `@Test` cases without `.serialized`  <!-- L119 -->
- Mocking frameworks that rely on runtime method swizzling instead of protocol-based fakes  <!-- L120 -->

## `standards/swift/refs/tooling.md`

- Wrap third-party dependencies behind your own module. Prefer packages with privacy manifests and signing.  <!-- L27 -->
- Keep `#if DEBUG` conditional compilation minimal and centralized — scattered debug-only branches rot because release builds and CI rarely exercise them.  <!-- L37 -->
- `swift test` for pure packages; `xcodebuild test -scheme ... -destination ...` for app targets needing a simulator.  <!-- L43 -->
- Cache `.build` and `~/.cache/org.swift.swiftpm` between runs, keyed on the `Package.resolved` hash.  <!-- L44 -->
- Order, fail fast: lint (`swiftlint --strict` / `swift format lint`), build, unit/Swift Testing, then UI/XCTest last or on a separate runner.  <!-- L45 -->
- Multi-platform packages: matrix the destinations; one platform build does not prove portability.  <!-- L46 -->
