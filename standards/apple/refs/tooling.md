---
last_reviewed: 2026-12-16
---

# Apple Tooling

The checks that replace prose rules once a project adopts them. The copy-ready kit (an `.xcconfig`, a CI script and a `.swiftlint.yml`) ships later; until then, add these by hand. Swift language tooling (strict concurrency, SwiftLint and SwiftFormat setup) lives in `swift/refs/tooling.md`.

## Major — Release build settings

- **Set the release configuration in an `.xcconfig`: `ENABLE_HARDENED_RUNTIME = YES`, `ENABLE_APP_SANDBOX = YES` (macOS), `CODE_SIGN_INJECT_BASE_ENTITLEMENTS[config=Release] = NO` (so `get-task-allow` never ships) and `ONLY_ACTIVE_ARCH = NO`.** Treat warnings as errors in CI so deprecation warnings (`NavigationLink(isActive:)`, `UIScreen.main`) fail the build.

## Major — CI signing script (macOS)

- **After archiving, run `codesign --verify --deep --strict` on the app, `codesign -d --entitlements -` to confirm no `get-task-allow` or unexpected `cs.*` exception, `xcrun notarytool submit --wait` (read `notarytool log` on rejection), `xcrun stapler validate`, `spctl -a -vv`, and `lipo -info` on the main binary to confirm the shipped architectures.** Any failure stops the release.

## Major — Accessibility audit

- **Add one XCUITest per key screen that navigates there and calls `try XCUIApplication().performAccessibilityAudit()` (Xcode 15+).** It checks contrast, hit regions, missing descriptions, Dynamic Type clipping and traits on iOS and macOS, but only for the screen on display.

## Major — SwiftLint rules for outdated patterns

- **Turn on `accessibility_label_for_image`, `accessibility_trait_for_button` and `private_swiftui_state`, and add `custom_rules` regexes that flag `PreviewProvider`, `ObservableObject`, `@StateObject`, `@EnvironmentObject`, `NavigationView`, `String(format:`, `.font(.system(size:` and `sleep(` in UI tests.** The regexes can misfire, so scope them with `included:` paths.
- **Upload-time checks stay late:** App Store Connect rejects missing required-reason declarations (ITMS-91053/91061) and a missing launch screen (ITMS-90870) only at upload, so the prose rules for them stay.
