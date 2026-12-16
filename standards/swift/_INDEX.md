<!-- Hand-maintained routing index. Keep in sync with SKILL.md frontmatter. -->
# swift Skills Index

## File Match (auto-check against the file you are editing)

| Skill | File pattern | Keywords |
| ----- | ------------ | -------- |
| **swift** | `**/*.swift` | Sendable, MainActor, actor isolation, Swift concurrency, async let, TaskGroup, structured concurrency, continuation, guard let, force unwrap, opaque type, existential, typed throws, Codable, weak self, unowned, retain cycle, Swift Testing, SwiftLint |
| swift → concurrency ref | — | Sendable, data race, strict concurrency, continuation, AsyncStream, actor, isolation, MainActor, Task, async, language mode, Swift 6 migration |
| swift → testing ref | `**/Tests/**`, `**/*Tests.swift` | Swift Testing, #expect, #require, XCTest, parameterized, coverage |
| swift → tooling ref | `Package.swift`, `Package.resolved`, `.swiftlint.yml`, `.swift-format`, `.github/workflows/**` | SwiftLint, swift-format, SPM, Package.resolved, xcodebuild, build settings |
| swift → interop ref | — | CoreFoundation, Unmanaged, takeRetainedValue, UnsafePointer, bridging header |

> Load `<SKILLS>/swift/SKILL.md` for any `.swift` file; it holds the core concurrency, memory, error and type rules.
> Load `<SKILLS>/swift/refs/concurrency.md` for `Sendable` design, isolation, the GCD and Combine exceptions or a Swift 6 migration; `<SKILLS>/swift/refs/testing.md` for tests; `<SKILLS>/swift/refs/tooling.md` for `Package.swift`, lint config, build settings or CI; `<SKILLS>/swift/refs/interop.md` for C, Objective-C or CoreFoundation bridging.
