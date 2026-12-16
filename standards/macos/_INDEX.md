<!-- Hand-maintained routing index. Keep in sync with SKILL.md frontmatter. -->
# macos Skills Index

## File Match (auto-check against the file you are editing)

| Skill | File pattern | Keywords |
| ----- | ------------ | -------- |
| **macos** | `**/*.entitlements`, `**/Info.plist` | AppKit, NSWindow, NSStatusItem, MenuBarExtra, menu bar app, WindowGroup, DocumentGroup, Settings scene, App Sandbox, entitlement, security-scoped, TCC, notarization, codesign, hardened runtime, Gatekeeper, Sparkle, XPC, SMAppService, NSPanel, Developer ID |
| macos → windows-and-scenes ref | — | WindowGroup, MenuBarExtra, NSStatusItem, NSPanel, openWindow, Commands, FocusedValue, DocumentGroup, activation policy, NSUndoManager |
| macos → sandbox-and-tcc ref | `**/*.entitlements`, `**/Info.plist` | App Sandbox, entitlement, TCC, hardened runtime, XPC, security-scoped |
| macos → distribution ref | `**/ExportOptions.plist`, `**/fastlane/**` | codesign, notarytool, staple, Developer ID, Sparkle, dmg, pkg, universal binary |

> Load `<SKILLS>/macos/SKILL.md` for macOS app targets. Shared Apple rules load from `<SKILLS>/apple/SKILL.md` (the `macos` vocab tag routes there too); Swift language rules live in `<SKILLS>/swift/`.
> Load `<SKILLS>/macos/refs/windows-and-scenes.md`, `sandbox-and-tcc.md` or `distribution.md` when the row above matches.
