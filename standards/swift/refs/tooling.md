---
last_reviewed: 2026-12-20
---

# Swift Tooling Kit

Copy-ready config for the checks that enforce this shelf. Versions at `last_reviewed`: SwiftLint 0.65.1, Swift 6.4.3, Xcode 27.2. Proven by cook's `kits/swift/` sample.

## Major — SwiftLint

```yaml
# .swiftlint.yml
opt_in_rules: [force_unwrapping, implicitly_unwrapped_optional, weak_delegate, unowned_variable_capture,
  unhandled_throwing_task, empty_count, first_where, contains_over_filter_count, fatal_error_message,
  strict_fileprivate, missing_docs]   # missing_docs: library targets
analyzer_rules: [unused_import, unused_declaration]
disabled_rules: [todo]
line_length: { warning: 120, error: 200 }
custom_rules:
  unchecked_sendable:
    regex: '@unchecked\s+Sendable|nonisolated\(unsafe\)'
    message: "Only with a lock guarding every mutable property and a comment saying how it is safe."
  no_print: { regex: '\b(print|NSLog)\(', excluded: '.*Tests?/.*', message: "Use os.Logger." }
  no_raw_unfair_lock: { regex: '\bos_unfair_lock\b', message: "Use Mutex or OSAllocatedUnfairLock." }
  disable_needs_reason:   # every swiftlint:disable says why after the rule list
    regex: 'swiftlint:disable(:next|:this|:previous)?(\s+[a-z_]+)+\s*$'
    message: "Say why: // swiftlint:disable:next force_cast - <reason>"
```

- **Enable the opt-in rules above** (`force_unwrapping`, `implicitly_unwrapped_optional`, `weak_delegate`, `empty_count`, `first_where`, `contains_over_filter_count`, `fatal_error_message`). `force_cast`, `force_try` and `trailing_comma` are on by default, but `force_unwrapping` is opt-in, so enable it given this shelf's stance on `!`.
- **Run `swiftlint --strict` in CI and plain `swiftlint` in a pre-commit hook on staged files.** Analyzer rules need the compiler log, so CI also runs `swiftlint analyze --compiler-log-path <log>`.

## Major — swift-format

- **Pick one formatting source of truth,** usually swift-format (`swift format`, config in `.swift-format`); use SwiftLint only for what it lacks, such as force-unwrap and complexity checks.
- **swift-format does not run on save or build by default.** Wire it into a pre-commit hook or build phase, and run `swift format lint --strict` before the linter.

```json
{
  "version": 1,
  "lineLength": 120,
  "indentation": { "spaces": 4 },
  "respectsExistingLineBreaks": true,
  "rules": {
    "NeverForceUnwrap": true,
    "NeverUseForceTry": true,
    "NeverUseImplicitlyUnwrappedOptionals": true,
    "OrderedImports": true,
    "UseLetInEveryBoundCaseVariable": true
  }
}
```

## Major — Compiler settings

- **`swift-tools-version` is the minimum toolchain that parses the manifest, not the language mode,** so set the mode explicitly per target with `.swiftLanguageMode(.v6)`. Tools-version 6.2 is needed for the settings below.

```swift
// swift-tools-version: 6.2
.target(name: "App", swiftSettings: [
    .swiftLanguageMode(.v6),
    .defaultIsolation(MainActor.self),   // apps only; libraries omit it
    .enableUpcomingFeature("NonisolatedNonsendingByDefault"),
    .enableUpcomingFeature("ExistentialAny"),
    .treatWarning("NoUseUnstructuredThrowingTask", as: .error),
    .treatWarning("ExplicitSendable", as: .error),   // library targets
])
```

- **Enable upcoming-feature flags per target for incremental migration,** such as `ExistentialAny` and `NonisolatedNonsendingByDefault` (the Approachable Concurrency behaviour).
- **Promote named warning groups to errors, not all warnings.** Each toolchain adds warnings (Swift 6.4 added `NoUseUnstructuredThrowingTask`), so blanket warnings-as-errors breaks builds on upgrade. Find a group with `-print-diagnostic-groups`. SwiftPM applies these to the root package only.
- **In Xcode, set `SWIFT_VERSION = 6` deliberately per target,** plus `SWIFT_DEFAULT_ACTOR_ISOLATION = MainActor` (apps), `SWIFT_APPROACHABLE_CONCURRENCY = YES`, and `SWIFT_WARNINGS_AS_ERRORS_GROUPS` instead of `SWIFT_TREAT_WARNINGS_AS_ERRORS`.
- **Check concurrency with a real build, not `swiftc -typecheck`.** Data-race errors such as `SendingClosureRisksDataRace` come from a later compiler stage that `-typecheck` skips.
- **Find slow type-checking on large literals and long expressions** with `-Xfrontend -warn-long-expression-type-checking=<ms>` and `-warn-long-function-bodies=<ms>`.

## Major — Dependencies and CI

- **Commit `Package.resolved` and prefer `.upToNextMajor(from:)` version requirements,** which accept backward-compatible fixes and block breaking major bumps. Use `.exact(_:)` only to avoid a known-bad version or reproduce a bug.
- **Add no new CocoaPods dependencies; use Swift Package Manager.** CocoaPods trunk has been read-only since 2026-12-02: existing pods still install, but no new pod or patched version can be published there. Keep an existing pod only until a Swift Package replaces it.
- **Never ship a package with a `.branch(_:)` or commit-based dependency;** SwiftPM rejects it under a version-pinned parent.
- **Pin the Xcode version in CI** (`DEVELOPER_DIR` or `xcode-select`); never trust "latest" on `macos-latest`.
- **Run the concurrency suite under Thread Sanitizer in CI** (`swift test --sanitize=thread`).
- **Find dead code with Outskirts** (`brew install tiny-earth-moon/tap/outskirts`), the fork of Periphery, which was archived in August 2026; it still answers to `periphery`.
