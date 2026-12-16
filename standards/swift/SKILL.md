---
name: swift
description: Swift 6.x language standards and code quality conventions. Use when writing or reviewing any Swift code — optionals, error handling, concurrency (actors, Sendable, @MainActor), value types, protocols and generics, memory management, naming, and access control.
metadata:
  triggers:
    files:
      - '**/*.swift'
    keywords:
      - Sendable
      - MainActor
      - actor isolation
      - Swift concurrency
      - async let
      - TaskGroup
      - structured concurrency
      - continuation
      - guard let
      - force unwrap
      - opaque type
      - existential
      - typed throws
      - Codable
      - weak self
      - unowned
      - retain cycle
      - Swift Testing
      - SwiftLint
  targets: "Swift 6.2+ in Swift 6 language mode; written against Swift 6.4.3 and Xcode 27.2"
  last_reviewed: 2026-12-16
---

# Swift Standards

This shelf covers Swift language correctness for Swift 6.2+ in Swift 6 language mode, built with Xcode 27 (Swift 6.4 features are marked); SwiftUI, scenes, signing and persistence live in the Apple, iOS and macOS shelves. Apply it in full to new targets. In existing code, match local conventions and propose migrations (language mode, `ObservableObject` to `@Observable`, XCTest to Swift Testing) as separate tasks, only where they pay off.

## Tools first

Build in Swift 6 language mode and run `swiftlint --strict`; fix everything they report. The compiler rejects most `Sendable` errors, and the SwiftLint kit flags force unwraps, `try!`, `print` and every `@unchecked Sendable`. Setup: `refs/tooling.md`.

## Critical — Concurrency safety

- **Never silence a data-race error with `@unchecked Sendable` or `nonisolated(unsafe)`.** Fix the race with a value type, an actor, `@MainActor` or `sending`. Use them only when a `Mutex` or lock guards every mutable stored property, with a justification comment saying how it is safe.
- **Know the module's default isolation before reasoning about a bare declaration.** New targets use Swift 6 language mode. Apps default to `MainActor` isolation; library and domain packages stay `nonisolated`, so never MainActor-bind a networking or domain package. SwiftPM sets it with `.defaultIsolation(MainActor.self)` (omitted means nonisolated); Xcode uses Default Actor Isolation.
- **Re-validate actor state after every `await`.** State can change while the actor is suspended, so never split a check and the mutation it guards across a suspension point.
- **Resume every continuation exactly once on every path.** Use `withChecked…Continuation`, audit every early `return` in the callback for a missed resume, never store a continuation beyond its scope, and do not wrap an API that already has an `async` overload.
- **Always `finish()` an `AsyncStream` continuation, and set a buffering policy for a producer that can outpace its consumer.** An unfinished stream suspends its consumer forever; the default buffer is unbounded.
- **Never force-decode Codable data that crosses a trust boundary** (network, user files, IPC). Only resources bundled at compile time may fail fast with a message.

## Major — Tasks and isolation

- **Prefer structured concurrency** (`async let`, task groups). Every unstructured `Task {}` has an owner that stores and cancels its handle; `Task.detached` almost never. Never add a `Task {}` in synchronous code just to silence an isolation error.
- **Cancellation is cooperative.** Long loops call `try Task.checkCancellation()`, SwiftUI uses `.task {}`, and a stored `Task` handle is cancelled explicitly in teardown.
- **Mark CPU-heavy work `@concurrent`.** Under Approachable Concurrency a `nonisolated async` function runs on the caller's actor, as a `nonisolated` synchronous function always does. Never block the main actor or a task with synchronous file or network I/O, a semaphore, a lock wait or `Thread.sleep`; it freezes the UI or starves the cooperative pool.
- **Do not reach for `actor` by default.** Most state belongs on `@MainActor` or in value types; use an actor for state shared and mutated across suspending contexts. Small synchronous critical sections use `Mutex` (macOS 15, iOS 18) or `OSAllocatedUnfairLock` (macOS 13, iOS 16), never raw `os_unfair_lock`.
- **No GCD or Combine as concurrency architecture.** No `DispatchQueue.main.async` in async code (use isolation or `MainActor.run`) and never as a competing way beside `@MainActor`, no semaphores bridging sync to async, no queues guarding state, no new Combine pipelines. New code uses `AsyncStream` and Observation (`@Observable`, not `ObservableObject`), `Task.sleep(for:)` for timers, `notifications(named:)` for notifications, and swift-async-algorithms for debounce. Exceptions: `refs/concurrency.md`.

## Major — Memory

- **Use `[weak self]` only for a real cycle or unwanted lifetime extension, not reflexively.** It is needed in closures stored on `self` (handlers, observers, `onComplete` properties; fix it at the capture site, the property declaration cannot), and in an indefinite `for await` loop in a `Task` stored on `self`, which you also cancel in teardown. Never rely on `deinit` to break a cycle the object itself is part of.
- **Use `unowned` only when the referenced object provably outlives the reference,** otherwise `weak`. Never use `unowned(unsafe)`.
- **Delegates are `weak` with `AnyObject`-constrained protocols, and a child's back-reference to its parent is `weak`.** A stored `Set<AnyCancellable>` or `Task` handle keeps its closures alive for the owner's lifetime; confirm that lifetime is intended.
- **Invalidate every `Timer` and `CADisplayLink` when its owner's lifecycle ends;** they retain their target, so `deinit` never runs. Remove block-based observer tokens explicitly, or use `notifications(named:)` in a cancellable `Task`.

## Major — Errors and optionals

- **Never force-unwrap (`!`) or force-cast (`as!`) in production paths.** For a true invariant, write `guard let x else { preconditionFailure("why") }`. No implicitly unwrapped optionals (`T!`) in new pure-Swift code, except `@IBOutlet` and Obj-C bridging.
- **Never use `try!` outside tests, and use `try?` only when nil is acceptable,** never to discard an error that matters. Throw; do not return `nil` for failure.
- **Untyped `throws` is the default.** Typed throws (`throws(E)`) only for closed error domains in libraries, generic error propagation and measured hot paths; a typed error is a breaking change.
- **Gate APIs newer than the deployment target with `if #available` and a real fallback.** Never raise the target to dodge the check.

## Major — Types and API design

- **Prefer a concrete type, then `some`, then `any`.** Never `any` where `some` compiles.
- **Do not extract a protocol until there are two real conformers or a genuine test seam;** a struct of closures is a valid dependency.
- **Protocol-extension methods that are not requirements dispatch statically,** so declare customization points as requirements.
- **Switch exhaustively over your own enums and avoid `default`,** so the compiler flags new cases; use `@unknown default` for non-frozen SDK enums.
- **Keep Codable wire DTOs separate from domain models.** Set key and date strategies on the decoder instead of hand-writing keys; write `init(from:)` only for versioned or polymorphic payloads.
- **No god singletons; inject dependencies.** `static let shared` only for stateless system facades (`URLSession.shared`); never `NotificationCenter` as an app-internal event bus.
- **Log with `os.Logger`, never `print()` or `NSLog` in production.** One static logger per category; mark an interpolated value `.public` only when it is provably not sensitive.
- **Use `private(set)` for externally read-only state and avoid `fileprivate`.** In library code, every public declaration gets an explicit access modifier and a `///` doc comment.

## Major — Performance

- **Optimize only where a profiler points at the line.**
- **`String.count` is O(n) because it counts grapheme clusters;** use `isEmpty` for emptiness and never call `count` repeatedly in a loop.
- **Use `NSCache`, which is bounded and memory-pressure-aware, instead of an unbounded `Dictionary` cache** that grows until the app is killed.
- **Use `InlineArray` (Swift 6.2) for small fixed-count hot-path storage** instead of `Array`; it is not copy-on-write, and its availability must match the deployment target.
- **Split an expression that is slow to type-check** into intermediate `let`s and give big collection literals explicit types (flags in `refs/tooling.md`).
