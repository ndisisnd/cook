# macos: Minor rules archived in v1.6.0

These rules were rated **Minor** (correct, but rare or style-only) in the v1.6.0
review and removed from the shipped shelf (decision F1). They are kept here,
unshipped, so any of them can be restored. Each line is the original rule text,
grouped by the file it came from, with its line number in the pre-v1.6.0 file.

Source: `workspace/improve/v1.6.0/drops/*.json`, approved entries with reason `minor`. Rules: 27.

## `standards/macos/SKILL.md`

- `@AppStorage`/`UserDefaults` for small preferences only. Per-window UI state in `@SceneStorage`.  <!-- L42 -->

## `standards/macos/refs/distribution.md`

- 1. **Pick the right certificate pair** for the distribution channel before anything else (table below) — signing with the wrong cert type is the most common first failure.  <!-- L6 -->
- 6. **Package**: `.dmg` for a simple drag-to-Applications app, `.pkg` when you need install scripts or system-level install locations.  <!-- L11 -->
| **Developer ID Installer** | Signs `.pkg` installers for outside-MAS distribution. Use `productsign`, not `codesign`. |  <!-- L24 -->
| **Apple Distribution** | Signs `.app` bundles for Mac App Store submission (older docs: "3rd Party Mac Developer Application"). |  <!-- L25 -->
| **Mac Installer Distribution** | Signs `.pkg` installers submitted *to* the Mac App Store (older name: "3rd Party Mac Developer Installer"). |  <!-- L26 -->
- **Sandboxing**: Sparkle 2 ships two XPC services so it can operate inside App Sandbox — `Installer.xpc` (required) and `Downloader.xpc` (optional; only if the app lacks `com.apple.security.network.client`). Enabled via `SUEnableInstallerLauncherService`/`SUEnableDownloaderService` Info.plist booleans, and requires a `com.apple.security.temporary-exception.mach-lookup.global-name` entitlement naming the bundle-ID-derived Mach service names.  <!-- L74 -->
- **`.dmg`** — the common single-`.app`, drag-to-`/Applications` flow. No install scripts, no elevated privileges. Build with `hdiutil` (built-in) or `create-dmg`. The `.app` inside must already be signed (Developer ID Application) and notarized; the outer `.dmg` is then separately notarized and stapled.  <!-- L86 -->
- **`.pkg`** — required for pre/post-install scripts, multiple components, system-level install locations (`/Library`, `LaunchDaemons`), or an Installer.app-guided flow. Build with `pkgbuild` + `productbuild`. Sign with `productsign` using a Developer ID Installer (outside MAS) or Mac Installer Distribution (MAS) certificate — never an Application certificate or `codesign` for a package.  <!-- L87 -->
- Signing summary: dmg's `.app` → Developer ID Application + Hardened Runtime + notarize + staple. pkg → Developer ID Installer via `productsign`, then (outside MAS) notarize the pkg and staple.  <!-- L88 -->

## `standards/macos/refs/hig-conventions.md`

- AppKit: content goes inside `NSGlassEffectView.contentView`, never behind glass as a sibling.  <!-- L10 -->

## `standards/macos/refs/localization.md`

- Keys are stable identifiers; the default value is the source-language text. Don't reuse one key for two different meanings just because the English happens to match.  <!-- L19 -->

## `standards/macos/refs/performance-accessibility.md`

- Avoid `AnyView` in hot hierarchies. Scale path: `List` → `Table` → lazy stacks → `NSTableView`/`NSCollectionView` when thousands of rows need cell reuse. Detail → sections below.  <!-- L9 -->
- **XPC service** (separate process) — reach for this when the goal is isolation, not just concurrency: (1) untrusted/attacker-controlled file parsing (a crash/exploit stays in the sandboxed helper); (2) plugin/third-party code execution; (3) sustained heavy CPU/memory you don't want sharing the app's memory ceiling; (4) work that should outlive the requesting UI process; (5) privilege separation. Trusted, "just slow" work belongs in an in-process `Task`/`OperationQueue`.  <!-- L47 -->
- Respect App Nap: `NSBackgroundActivityScheduler` for deferrable work, `ProcessInfo.beginActivity(options:reason:)` for user-visible long work that must not be napped, and tolerance on every timer.  <!-- L52 -->

## `standards/macos/refs/sandbox-and-tcc.md`

- `com.apple.security.cs.allow-unsigned-executable-memory` — allows unsigned/self-modifying code pages; broadly increases injection surface. Avoid.  <!-- L60 -->

## `standards/macos/refs/windows-and-scenes.md`

- Primary actions get keyboard shortcuts; respect standard ones (⌘, ⌘W ⌘Q ⌘N). Attach `.keyboardShortcut` to the same action used in-window; don't duplicate. Label the item "Settings…", not "Preferences…". Every custom control needs a full keyboard path.  <!-- L13 -->
- `DocumentGroup` + `FileDocument` for value-type documents (auto-wires Open/Save/Recents). `ReferenceFileDocument` only for reference-semantic models — load-test large-document save latency (saves have been observed on the main thread). Drop to `NSDocument` for custom undo/autosave/versioning or complex file packages. Detail → Document-Based Apps section below.  <!-- L16 -->
- Use `.onOpenURL { }` for custom URL schemes; drop to raw `NSAppleEventManager` only for Apple Event classes beyond a simple GET-URL.  <!-- L21 -->
- Dock-click reopen: if it must show a window, test that `applicationShouldHandleReopen(_:hasVisibleWindows:)` actually fires under the SwiftUI lifecycle on your deployment target. If it does not, fall back to `applicationWillBecomeActive(_:)` guarded by a visible-window check — that callback fires on *every* activation (Cmd-Tab, alert dismissal).  <!-- L22 -->
- Window state restoration is automatic across relaunch — opt out per-scene with `.restorationBehavior(...)` only with a reason (e.g. an About window).  <!-- L36 -->
- Attach `.keyboardShortcut(_:modifiers:)` to the same `Button`/action used in-window — don't duplicate a shortcut between a menu command and an in-view control.  <!-- L62 -->
- `DocumentGroup` + `FileDocument` for straightforward **value-type** documents — auto-wires Open, Save, and Recents. Declare your `UTType`s and register them as exported/imported content types in the target.  <!-- L75 -->
- Use `ReferenceFileDocument` only for reference-semantic/shared-mutable document models — and **load-test large-document save latency** (`ReferenceFileDocument` saves have been observed on the main thread; treat large saves as a beachball risk).  <!-- L76 -->
- Drop to `NSDocument`/`NSDocumentController` (the full AppKit document architecture) for per-document undo-manager customization beyond SwiftUI's defaults, custom autosave/versioning policy, multi-representation documents, or complex file-package handling. SwiftUI's document story is intentionally lightweight and currently underpowered for non-trivial document requirements.  <!-- L77 -->
- Duplicating a keyboard shortcut between a menu command and an in-view control  <!-- L87 -->
- `ReferenceFileDocument` for a value-type document, or shipping large-document saves without latency-testing them  <!-- L88 -->
