---
last_reviewed: 2026-12-16
---

# iOS Testing

iOS deltas only. Unit tests, Swift Testing and fakes live in `swift/refs/testing.md`; accessibility audits in `apple/SKILL.md`.

## Major — Test split and XCUITest

- **Put most coverage in Swift Testing unit and integration tests, and keep XCUITest (Swift Testing does not drive UI) to critical flows: sign-in, purchase, onboarding and the main task.** Run both through an `.xctestplan` with named configurations (locale, Dynamic Type, region).
- **Query UI elements by `accessibilityIdentifier`, never by visible text or element index, because labels get localized.**
- **Wait with `waitForExistence(timeout:)` or expectations, never `sleep`.**
- **Launch each test with `launchArguments` or `launchEnvironment` for test mode (in-memory store, stubbed network, fixed clock, animations off), and have each test own and reset its data so order never matters.** Wrap each screen in a page object that exposes actions such as `signIn(email:password:)`.
- **Pre-grant system permission alerts with `xcrun simctl privacy <device> grant <service> <bundle-id>`, or handle them with `addUIInterruptionMonitor`.**

## Major — Snapshots, devices and launch

- **Pin device, OS, scale, appearance and Dynamic Type size per snapshot and record on one CI image; cover light and dark, the largest accessibility size and a right-to-left locale for core screens.**
- **Run UI and snapshot suites on the smallest and largest supported iPhone, an iPad in a resized window, the iPhone Duo inner display (Xcode 27.1 simulator) when the app supports iOS 27.1, and the oldest supported iOS so `#available` fallbacks execute.**
- **Fail on cold-launch regressions with `XCTApplicationLaunchMetric`, use `XCTOSSignpostMetric` for custom intervals, and watch hangs and launch time in Xcode Organizer and MetricKit after release.**
