---
name: macos
description: macOS app development standards — Apple-silicon architectures, AppKit bridging, scenes, windows, menus and menu bar apps, App Sandbox and TCC, hardened runtime, Developer ID signing and notarization, Mac App Store and Sparkle distribution, XPC and login items. Scoped to macOS only — not iOS/iPadOS/watchOS/visionOS. Shared Apple rules (Keychain, permissions, privacy manifest, state, accessibility, localization, Liquid Glass) load from the apple shelf.
metadata:
  triggers:
    files:
      - '**/*.entitlements'
      - '**/Info.plist'
    keywords:
      - AppKit
      - NSWindow
      - NSStatusItem
      - MenuBarExtra
      - menu bar app
      - WindowGroup
      - DocumentGroup
      - Settings scene
      - App Sandbox
      - entitlement
      - security-scoped
      - TCC
      - notarization
      - codesign
      - hardened runtime
      - Gatekeeper
      - Sparkle
      - XPC
      - SMAppService
      - NSPanel
      - Developer ID
  targets: "macOS 26+ deployment · built with Xcode 27 / macOS 27 SDK · Swift 6.2+"
  last_reviewed: 2026-12-16
---

# macOS Standards

This shelf covers macOS app targets only (baseline as of Oct 2026, re-checked on `last_reviewed`: build with Xcode 27, Xcode 26+ accepted for uploads); the rules shared with iOS, such as Keychain, permissions and ISO 8601 wire formats, live in `apple`, which always loads with this shelf, and Swift language rules live in `swift`.

## Critical — Architectures

- **Check the shipped architectures whenever the deployment target reaches macOS 27.** Xcode 27 resolves `$(ARCHS_STANDARD)` to arm64 plus x86_64 below a macOS 27 target and to arm64 only at 27 or later, with no warning, so add `x86_64` to `ARCHS` explicitly to stay universal and verify with `lipo -info`. macOS 27 runs only on Apple silicon (macOS 26 is the last Intel release), and macOS 27 is the last release with general Rosetta 2 support (Apple support article 102527), so build no new component that depends on Rosetta.

## Critical — Sandbox and file access

- **Turn the App Sandbox on (it is mandatory for every Mac App Store submission) and grant the narrowest entitlements.** A missing entitlement means TCC never prompts and access fails silently.
- **Reach user files only through user intent (`NSOpenPanel`, `fileImporter`, drag and drop) and use the URL the panel returns,** since a self-derived path to the same file carries no sandbox extension. Persist access with security-scoped bookmarks (`com.apple.security.files.bookmarks.app-scope` or `.document-scope`), never a path string, balance every `startAccessingSecurityScopedResource()` with a `stop`, and re-create the bookmark when `bookmarkDataIsStale` is true.

## Critical — Signing and helpers

- **Outside the Mac App Store, ship with Developer ID signing, the hardened runtime and notarization; macOS 15 removed the easy Gatekeeper bypass.** Leave every hardened-runtime exception off unless a specific need is documented (`refs/sandbox-and-tcc.md`), sign inside-out, and notarize with `notarytool`, never `altool` (`refs/distribution.md`).
- **Isolate untrusted parsing or privileged work in an XPC service (privilege separation and crash isolation), and validate callers by their code signature from the audit token, never by PID** (`refs/sandbox-and-tcc.md`).

## Major — App structure

- **Use SwiftUI first and wrap only the missing AppKit control (`NSViewRepresentable`), never a whole screen; AppKit is `@MainActor`-only, so keep strict concurrency on and never call it off the main thread.**
- **Keep `@NSApplicationDelegateAdaptor` a thin bridge, not a parallel architecture, used only for pre-UI setup in `applicationDidFinishLaunching`, `applicationShouldTerminateAfterLastWindowClosed`, Dock-icon reopen, Apple events beyond simple URL opens, and `NSStatusItem` setup.**
- **Set the deployment target to macOS 26 for new apps (Liquid Glass APIs, `Observations`); go lower (15, or 14 as the `@Observable` floor) only for a stated user-base reason.**
- **Avoid iOS-isms on the Mac: every feature is reachable from a full menu bar, navigation is never hidden, and no control relies on touch-only affordances.** Pick the right scene type and build menus with `Commands` (`refs/windows-and-scenes.md`).
- **Do not expect Dynamic Type on the Mac: the `DynamicTypeSize` API exists, but `Font.TextStyle` text in third-party apps does not follow the system-wide text-size setting, and users mostly adjust size with display scaling.** Still use text styles and `@ScaledMetric` for custom sizes, padding and icons, offer an in-app text-size control (for example `.dynamicTypeSize` on the window) when reading comfort matters, and check the layout at several sizes.

## Major — Permissions, background work and updates

- **Know a resource's TCC grant path before writing the request: Full Disk Access has no prompt API, and Accessibility, Screen Recording and Input Monitoring end in System Settings.** Develop with a stable signing identity so grants survive rebuilds (`refs/sandbox-and-tcc.md`).
- **Register login items, agents and daemons with `SMAppService`, never `SMLoginItemSetEnabled` or `SMJobBless`; users can revoke them in System Settings, so design for it, and prefer a user-level launch agent over a daemon unless root is required.** Respect App Nap, do not poll where change notifications exist, and set a tolerance on every timer.
- **Ship updates outside the Mac App Store with Sparkle 2 only, and keep a second build configuration without Sparkle for the Mac App Store,** where self-updating is disallowed (guideline 2.4.5(vii)) even with Sparkle's sandboxed XPC installer (`refs/distribution.md`).
