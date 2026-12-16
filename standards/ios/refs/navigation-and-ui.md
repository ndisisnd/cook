---
last_reviewed: 2026-12-16
---

# iOS Navigation, Scenes and UI

Depth for scene migration, navigation, presentation, adaptivity and iOS controls. Shared state, accessibility and Liquid Glass rules live in `apple/SKILL.md`.

## Critical — Scene migration

- **When migrating a UIKit app to scenes, move URL handling, universal links, quick actions and `UIScreen.main` lookups to scene APIs (`scene(_:openURLContexts:)`, `scene(_:continue:)`, `windowScene.screen`).** Multiple windows are not required, and `UIApplicationDelegate` is not deprecated.
- **Upgrade a cross-platform shell to its scene-migration release instead of hand-patching the generated host app:** Flutter 3.41+ (it migrates only an unmodified `AppDelegate`), Expo SDK 58 (opt-in `ios.enableSceneSupport` from 57.0.23), Capacitor 8.5 (`npx cap migrate`).

## Major — Scenes and navigation

- **On iPad several scenes run at once: `@State` and `@SceneStorage` are per window, and app-wide state lives in an object injected through `.environment`.** Keep `@SceneStorage` to small UI state (selected tab, scroll anchor, draft text), never model data or secrets.
- **Own the `NavigationStack(path:)` path in a router or the root view, and attach each `navigationDestination(for:)` once inside the stack, never inside a lazy container,** where it silently fails.
- **Give each tab its own stack and path (re-selecting the tab pops to root); use `NavigationSplitView` for list-detail content that becomes columns on iPad, and `TabView` with the `Tab` type (iOS 18+), `Tab(role: .search)` and `.tabViewStyle(.sidebarAdaptable)`.**
- **Restore navigation only after data loads; a restored ID whose record was deleted shows a not-found state, not a crash.**
- **Prefer universal links (`https`) over custom URL schemes, which can be hijacked.** They need the Associated Domains entitlement (`applinks:example.com`) and an `apple-app-site-association` file at `/.well-known/` served as JSON over HTTPS without redirects. A link that needs auth stores the pending route, completes sign-in, then navigates.

## Major — Presentation and adaptivity

- **Drive sheets from an item (`.sheet(item:)` or `.fullScreenCover(item:)` with an `Identifiable` value), not a Bool plus an optional, and present one at a time:** dismiss, then present the next from `onDismiss` or a state change.
- **Guard unsaved input with `.interactiveDismissDisabled(hasUnsavedChanges)` plus a confirmation; never lose input silently.**
- **Give multi-detent sheets `.presentationDetents` (`.medium`, `.large`, `.fraction`, `.height`) and `.presentationDragIndicator(.visible)`, and make the content scroll inside the smallest detent at the largest Dynamic Type size.** Card-to-detail transitions use `.navigationTransition(.zoom(sourceID:in:))` with `.matchedTransitionSource` (iOS 18+).
- **Every layout survives any width from compact iPhone to full iPad, and size-class changes rebuild views, so keep state above the branch.** On iPhone Duo, reserve space near system UI with `ReservedRegion` (`UIViewReservedRegion` in UIKit), not hard-coded insets; custom bottom bars use `.safeAreaBar` or `.safeAreaInset` so scroll-edge effects work.

## Major — Controls, lists and feedback

- **Give a screen one prominent action (`.borderedProminent` or `.glassProminent`), and give destructive actions `Button(role: .destructive)` plus `.confirmationDialog` when the loss cannot be undone.**
- **Combine a cell into one accessibility element (`.accessibilityElement(children: .combine)`), mirror swipe actions as accessibility actions, and announce async results that move no focus with `AccessibilityNotification.Announcement`.** Test at `AX5` and `xSmall`.
- **Build lists with `List` or `LazyVStack`, stable IDs, `.refreshable`, `.searchable` and `.swipeActions`; in forms use `@FocusState`, `.submitLabel`, and the right `keyboardType` and `textContentType` (`.oneTimeCode`, `.newPassword`, `.emailAddress`) so AutoFill works.**
- **Render toasts from one host at the root (an `@Observable` `ToastCenter` in the environment, drawn with `.overlay(alignment: .bottom)` above the tab bar).** Queue them one at a time, auto-dismiss after at least 4 seconds, pause on VoiceOver focus, and post an accessibility announcement for each. A toast confirms; it never carries an error the user must act on (use inline messages or `.alert`), and an undo toast keeps the action reversible until it closes.
