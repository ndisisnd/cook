---
last_reviewed: 2026-12-16
---

# Swift Concurrency — depth

The core concurrency rules are in `SKILL.md`; this file adds depth for `Sendable` design, isolation and migration.

## Major — Sendable and isolation

- **Make types `Sendable` by design.** `public` library types must declare it, because implicit conformance stops at the module boundary; `~Sendable` (Swift 6.4) states that a type is deliberately not `Sendable`.
- **Use `sending` (SE-0430) to hand a non-`Sendable` value with no other owners across an isolation boundary,** instead of making the type `Sendable`.
- **`deinit` is nonisolated, so never touch isolated state there.** Use `isolated deinit` (Swift 6.2, check availability) or an explicit `invalidate()` called before release.
- **An isolated conformance such as `extension Model: @MainActor Equatable` (SE-0470) is usable only on the main actor,** never where `Sendable` or `SendableMetatype` is required. Default `MainActor` isolation already implies `InferIsolatedConformances`; mark a conformance `nonisolated` when it is used off the main actor, such as `Codable` decoded in a background task.

## Major — The GCD and Combine exception list

GCD and Combine are allowed only here; platform shelves defer to this list.

1. `DispatchQueue.main.async` for next-runloop-tick deferral in synchronous AppKit or UIKit paths.
2. Callback- or queue-based APIs that require a `DispatchQueue` parameter (AVFoundation delegates, `Network.framework`, C libraries), wrapped at the boundary with a continuation or `AsyncStream`.
3. Existing Combine code and publisher-only framework APIs: keep them and bridge out with `.values`; never mix Combine and `await` in one flow.

## Major — Observation, cleanup and migration

- **On a 26+ deployment floor, use `Observations { model.value }`** instead of hand-rolled `withObservationTracking` loops.
- **Use `withTaskCancellationShield { }` (SE-0504, Swift 6.4) for cleanup that must finish even when cancelled.** It is not back-deployed, so gate it with `#available`.
- **Migrate existing modules one at a time, leaf modules first,** raising strict checking from minimal to targeted to complete before setting the Swift language version to 6 (`.swiftLanguageMode(.v6)` in SwiftPM). `@preconcurrency import` is a temporary bridge: it silences, it does not fix.
- **Put `@preconcurrency` on your own declarations** to keep Swift 5 mode clients compiling while you enforce Swift 6 internally.
