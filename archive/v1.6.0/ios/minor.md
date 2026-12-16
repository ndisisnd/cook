# ios: Minor rules archived in v1.6.0

These rules were rated **Minor** (correct, but rare or style-only) in the v1.6.0
review and removed from the shipped shelf (decision F1). They are kept here,
unshipped, so any of them can be restored. Each line is the original rule text,
grouped by the file it came from, with its line number in the pre-v1.6.0 file.

Source: `workspace/improve/v1.6.0/drops/*.json`, approved entries with reason `minor`. Rules: 19.

## `standards/ios/refs/app-lifecycle-and-navigation.md`

- `.inactive` → transient (app switcher, Control Center); do not tear down here.  <!-- L13 -->
- Multiple-window support is not required: `UIApplicationSupportsMultipleScenes = NO` is fine. `UIApplicationDelegate` is not deprecated; it keeps process-level events. Move UI logic to the scene delegate (TN3187).  <!-- L23 -->
- Route values are small `Hashable` enums or IDs, never view models or views.  <!-- L30 -->
- `fullScreenCover` only for immersive or blocking flows (onboarding, camera, sign-in that gates the app). Everything else is a sheet.  <!-- L71 -->
- iPhone Duo (iOS 27.1): the outer display behaves like a standard iPhone (compact/regular portrait, compact/compact landscape). The inner display reports regular/regular — the first iPhone to do so. Build with the iOS 27.1 SDK to use the full inner display. Do not build per-pose layouts.  <!-- L79 -->
- Persist the navigation path as `[Route]` with `Codable` routes, or `NavigationPath.codable` (`NavigationPath.CodableRepresentation`). Decode failures fall back to root, never crash.  <!-- L87 -->

## `standards/ios/refs/background-and-notifications.md`

- Background `URLSession` — uploads and downloads that must finish while the app is suspended.  <!-- L13 -->
- Prefer `.provisional` authorization for low-stakes updates: delivers quietly with no prompt.  <!-- L28 -->
- Notification Service Extension (`mutable-content: 1`) to decrypt or attach media; it has a short time budget, so always deliver the best-attempt content.  <!-- L39 -->
- `interruptionLevel`: `.timeSensitive` needs the capability and user setting; `.critical` needs an Apple entitlement. Do not abuse either.  <!-- L40 -->
- An activity lives at most 8 hours, then stays on the Lock Screen up to 4 more hours after it ends. Always end activities explicitly with a final state.  <!-- L48 -->

## `standards/ios/refs/distribution.md`

- Version (`CFBundleShortVersionString`) is the user-facing semver; build (`CFBundleVersion`) is a monotonically increasing number set by CI. Never bump build numbers by hand.  <!-- L25 -->
- Check that minimum OS and required device capabilities (`UIRequiredDeviceCapabilities`) did not change by accident between releases — raising them strands existing users.  <!-- L48 -->

## `standards/ios/refs/privacy-and-permissions.md`

- When-in-use location before Always; Always only with a clear feature need.  <!-- L15 -->
- Never reward or block features based on the ATT answer.  <!-- L24 -->

## `standards/ios/refs/testing.md`

- iPad in a resized window (not only full screen) — Split View and Stage Manager widths.  <!-- L37 -->

## `standards/ios/refs/ui-and-accessibility.md`

- Keep the content behind interactive only when needed: `.presentationBackgroundInteraction(.enabled(upThrough: .medium))`.  <!-- L42 -->
- `.scrollDismissesKeyboard(.interactively)` on scrolling forms. Never cover the focused field.  <!-- L61 -->
- `#Preview` macro, never `PreviewProvider` in new code. Add variants for dark mode, the largest Dynamic Type size, and a right-to-left locale.  <!-- L71 -->
