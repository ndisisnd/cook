---
name: ios
description: iOS/iPadOS app development standards — scene lifecycle and the iOS 27 SDK rules, navigation and sheets, iPad and foldable adaptivity, UI components, background work, push, Live Activities and widgets, tracking and accounts, App Store distribution, and UI testing. Scoped to iOS/iPadOS only — not macOS/watchOS/visionOS. Shared Apple rules (Keychain, permissions, privacy manifest, state, accessibility, localization) load from the apple shelf.
metadata:
  triggers:
    files:
      - '**/Info.plist'
      - '**/*.entitlements'
      - '**/PrivacyInfo.xcprivacy'
    keywords:
      - iOS
      - iPadOS
      - iPhone
      - iPad
      - UIKit
      - UIApplication
      - UIScene
      - SceneDelegate
      - scenePhase
      - presentationDetents
      - size class
      - universal link
      - BGTaskScheduler
      - APNs
      - Live Activity
      - WidgetKit
      - App Tracking Transparency
      - Sign in with Apple
      - TestFlight
      - provisioning profile
      - XCUITest
  targets: "iOS/iPadOS 18+ deployment · built with Xcode 27 / iOS 27 SDK (App Store minimum: Xcode 26 / iOS 26 SDK until April 2027) · Swift 6.2+"
  last_reviewed: 2026-12-16
---

# iOS Standards

This shelf covers iOS and iPadOS app targets and their extensions (widgets, notification service, App Intents); the rules shared with macOS (SDK baseline, Keychain, permissions, privacy manifest) live in `apple`, which always loads with this shelf, and Swift language rules live in `swift`. The iOS 27 SDK rules below apply to anything built with Xcode 27; uploads built with Xcode 26 stay accepted until April 2027 (baseline first set in Oct 2026, re-checked on `last_reviewed`).

## Critical — iOS 27 SDK

- **Adopt the scene lifecycle: a UIKit app built with the iOS 27 SDK that has no scene manifest fails to launch.** SwiftUI `App` apps already comply. A UIKit app needs `UIApplicationSceneManifest` with at least one scene configuration (or `application(_:configurationForConnecting:options:)`) and a `UIWindowSceneDelegate`; a manifest holding only `UIApplicationSupportsMultipleScenes` does not count. Details: `refs/navigation-and-ui.md`.
- **Declare a launch screen (`UILaunchScreen`, `UILaunchScreens`, `UILaunchStoryboardName` or `UILaunchStoryboards` in `Info.plist`), or an iOS 27 SDK upload fails with ITMS-90870 (TN3208).** Local validation does not catch it.
- **Liquid Glass is always on with the iOS 27 SDK; `UIDesignRequiresCompatibility` is ignored and there is no opt-out left.** Re-record all snapshots in one dedicated change before reviewing feature diffs.

## Major — Lifecycle and navigation

- **Set the deployment target to iOS 18 for new apps.** iOS 17 is the practical floor: it keeps `@Observable` and SwiftData but loses the `Tab` type, zoom transitions and control widgets. Gate newer APIs (Liquid Glass is iOS 26) with `if #available`.
- **Use `@UIApplicationDelegateAdaptor` only for APNs token callbacks (`didRegisterForRemoteNotificationsWithDeviceToken`), background `URLSession` events (`handleEventsForBackgroundURLSession`) and SDK setup that demands a delegate.**
- **Save and pause on `scenePhase` changes; never assume an app-level terminate callback runs.** On `.background`, persist unsaved state, stop timers and end non-essential work; on `.active`, refresh stale data.
- **Navigate with `NavigationStack` driven by value-typed paths and `navigationDestination(for:)`, one stack per tab.** Never use `NavigationView`, `NavigationLink(isActive:)` or `NavigationLink(tag:selection:)`.
- **Route deep links, universal links, quick actions, Spotlight and widget taps through one parser into the navigation path,** never through scattered `onOpenURL` handlers.

## Major — Layout and UI

- **Lay out from size classes and available space (read `horizontalSizeClass`, or measure with `ViewThatFits` or `onGeometryChange`), never from `userInterfaceIdiom`, orientation or `UIScreen.main.bounds`.** iPad windows resize freely and the iOS 27 SDK extends resizing to iPhone, so remove the deprecated `UIRequiresFullScreen`. iPhone Duo (iOS 27.1) is the first iPhone with a regular width and regular height display.
- **Every screen works at the largest accessibility Dynamic Type size, with VoiceOver, and with Reduce Motion, and hit targets are at least 44×44 pt** (extend small visuals with `.contentShape(Rectangle())` and padding).
- **Use system components first: sheets with detents, `Button` roles, toolbars and `TabView`.** Never build a custom `ZStack` and offset sheet where `.sheet` with `.presentationDetents` works. iOS has no native toast, so use one overlay host at the root (`refs/navigation-and-ui.md`).

## Major — Background work

- **`BGTaskScheduler` tasks may never run, so never put correctness-critical work only in a background task.** Silent pushes are throttled too. Details: `refs/background-and-notifications.md`.
- **Ask for notification permission in context, after the user sees the value, or use provisional authorization.**

## Major — Accounts and tracking

- **Let users who can create an account delete it in the app (5.1.1(v)), and pair any third-party or social login with an equivalent privacy-preserving option such as Sign in with Apple (4.8).** Both are common App Review 5.1.1 and 4.8 rejections; details: `refs/privacy-and-accounts.md`.
