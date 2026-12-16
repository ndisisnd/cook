<!-- Hand-maintained routing index. Keep in sync with SKILL.md frontmatter. -->
# apple Skills Index

## File Match (auto-check against the file you are editing)

| Skill | File pattern | Keywords |
| ----- | ------------ | -------- |
| **apple** | `**/Info.plist`, `**/*.entitlements`, `**/PrivacyInfo.xcprivacy`, `**/*.xcstrings` | SwiftUI, Keychain, privacy manifest, @Observable, ObservableObject, SwiftData, Core Data, String Catalog, FormatStyle, Liquid Glass, VoiceOver, Dynamic Type |
| apple → tooling ref | `**/*.xcconfig`, `**/.swiftlint.yml`, `**/*UITests/**` | performAccessibilityAudit, notarytool, codesign, stapler, SwiftLint |

> Load `<SKILLS>/apple/SKILL.md` for any iOS, iPadOS or macOS app work. It co-loads with `<SKILLS>/ios/SKILL.md` or `<SKILLS>/macos/SKILL.md`: the `ios` and `macos` vocab tags route to `domain:apple` too, so a platform task always gets the shared rules.
> Load `<SKILLS>/apple/refs/tooling.md` when setting up release build settings, a CI signing script, accessibility audits, or SwiftLint rules for an Apple app.
