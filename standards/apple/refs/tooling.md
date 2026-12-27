---
last_reviewed: 2026-12-17
---

# Apple Tooling Kit

Copy-ready checks; cook's `kits/apple/` sample proves each fires. Swift language tooling lives in `swift/refs/tooling.md`.

## Major — Release build settings and checks

```
// Release.xcconfig
ENABLE_HARDENED_RUNTIME = YES
ENABLE_APP_SANDBOX = YES                  // macOS
CODE_SIGN_INJECT_BASE_ENTITLEMENTS = NO   // get-task-allow never ships
ONLY_ACTIVE_ARCH = NO
SWIFT_TREAT_WARNINGS_AS_ERRORS = YES
```

```bash
# macOS release check on the archived app; any failure stops the release
set -e
codesign --verify --deep --strict "$APP"
codesign -d --verbose=2 "$APP" 2>&1 | grep -q 'flags=.*runtime'
ENTS=$(codesign -d --entitlements - --xml "$APP" 2>/dev/null)  # never pipe
! grep -qE 'get-task-allow|security\.cs\.' <<<"$ENTS" || exit 1  # drop cs\. if reviewed
lipo -info "$APP/Contents/MacOS/$NAME"
xcrun notarytool submit "$APP.zip" --keychain-profile notary --wait   # rejected: notarytool log <id>
xcrun stapler staple "$APP" && spctl -a -vv "$APP"
```

## Major — Accessibility audit

- **Add one XCUITest per key screen that calls `try XCUIApplication().performAccessibilityAudit()` (Xcode 15+).** It checks contrast, hit regions, labels, Dynamic Type clipping and traits, but only on the screen on display.

## Major — SwiftLint rules for outdated patterns

```yaml
opt_in_rules: [accessibility_label_for_image, accessibility_trait_for_button, private_swiftui_state]
custom_rules:
  preview_provider: { regex: '\bPreviewProvider\b', message: "Use #Preview." }
  legacy_observation: { regex: '\bObservableObject\b|@(StateObject|EnvironmentObject|ObservedObject|Published)\b', message: "Use @Observable." }
  navigation_view: { regex: '\bNavigationView\b|NavigationLink\(isActive:', message: "Use NavigationStack." }
  string_format: { regex: 'String\(format:', message: "Use FormatStyle." }
  fixed_font_size: { regex: '\.font\(\.system\(size:', message: "Use a text style." }
  ui_test_sleep: { regex: '\b(sleep|usleep)\(', included: '.*UITests/.*', message: "Use waitForExistence." }
```

- **App Store Connect checks required-reason APIs (ITMS-91053/91061) and the launch screen (ITMS-90870) only at upload,** so those prose rules stay.
