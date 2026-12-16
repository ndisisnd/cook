---
last_reviewed: 2026-12-16
---

# macOS Windows, Scenes, Menus and Documents

Depth for scene choice, window ownership, menu bar apps, commands and document apps.

## Major — Scenes and windows

- **Pick the right scene: `WindowGroup` for windows the user can open several of, `Window` for a true singleton (never a `WindowGroup` where only one instance should exist), `Settings` (a `TabView` of panes opened with `SettingsLink`, where changes apply immediately; it wires ⌘, and the "Settings…" item, so never hand-build a Preferences window), `MenuBarExtra` for a status-bar item, and `DocumentGroup` for document apps.**
- **Open and close windows with the `openWindow` and `dismissWindow` environment actions (data-driven: `WindowGroup(for:)` plus `openWindow(value:)`), and set geometry with `.defaultSize`, `.defaultWindowPlacement` and `.windowResizability(.contentSize)`.**
- **Own a programmatic `NSWindow` with a retained `NSWindowController`, and retain any `NSStatusItem` strongly, or they silently vanish.** Never toggle `isReleasedWhenClosed` to hide a close crash; fix the ownership.

## Major — Menu bar apps

- **Use `MenuBarExtra` (`.window` style for popover content); drop to `NSStatusItem` with `NSPanel` only for non-activating panels or custom positioning.**
- **Opening Settings from an `.accessory` (menu-bar-only) app needs an activation-policy recipe, because the app has no normal activation.** First call `NSApp.setActivationPolicy(.regular)` and `NSApp.activate()` (macOS 14+; `activate(ignoringOtherApps:)` is deprecated). Then open Settings with `@Environment(\.openSettings)` (macOS 14+) or the `showSettingsWindow:` action. When the window closes, flip the policy back to `.accessory`. Trigger it through `NotificationCenter` rather than across view layers, and hide any stray blank window first.

## Major — Menus and keyboard

- **Give the app a full menu bar (App, File, Edit, View, Window, Help) with every feature reachable from it, built with `.commands {}`, `CommandGroup` and `CommandMenu`.** Never mutate `NSMenu` directly unless bridging a legacy AppKit menu, and feed the focused window's context to commands with `@FocusedValue` (view-scoped, read-only) or `@FocusedBinding` with `.focusedSceneValue` (scene-scoped, mutable), the SwiftUI equivalent of the AppKit responder chain for document-aware commands such as Delete, Undo and Save.
- **Respect the standard shortcuts (⌘, ⌘W ⌘Q ⌘N, ⌘Z and ⇧⌘Z), and give every custom control a full keyboard path; never ship a mouse-only control.**

## Major — Documents and undo

- **Register every content-mutating action with an `NSUndoManager` scoped per document or window (weak targets) so ⌘Z works, and use `NSFileCoordinator` when another process may edit the file.** Autosave in place and dirty-state tracking are expected.
- **Load-test large saves with `ReferenceFileDocument`, whose saves have been seen running on the main thread.**
