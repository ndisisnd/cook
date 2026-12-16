---
name: apple
description: Shared Apple-platform standards for iOS, iPadOS and macOS apps — SDK baseline, SwiftUI app structure and Observation state, Keychain, permissions and privacy manifests, sign-in and transport security, signing secrets, Liquid Glass, accessibility, localization and formatting, and SwiftData/Core Data. Loads with the ios or macos shelf, which hold the platform-only rules.
metadata:
  targets: "iOS/iPadOS 18+ and macOS 26+ deployment · Xcode 27 with the iOS 27 / macOS 27 SDKs · Swift 6.2+"
  last_reviewed: 2026-12-16
  triggers:
    files:
      - '**/Info.plist'
      - '**/*.entitlements'
      - '**/PrivacyInfo.xcprivacy'
      - '**/*.xcstrings'
    keywords:
      - SwiftUI
      - Keychain
      - privacy manifest
      - "@Observable"
      - ObservableObject
      - SwiftData
      - Core Data
      - String Catalog
      - FormatStyle
      - Liquid Glass
      - VoiceOver
      - Dynamic Type
---

# Apple Platform Standards

This shelf holds the rules shared by iOS and macOS apps; it loads with `ios` or `macos`, which hold the platform-only rules, and Swift language rules live in `swift`.

## Tools first

The checks in `refs/tooling.md` (release build settings, a CI signing script, accessibility audits in UI tests, SwiftLint rules for outdated SwiftUI patterns) catch part of what follows. Until a project has them, every rule below applies in full.

## Critical — Secrets and Keychain

- **Store tokens, passwords and keys in the Keychain, never in `UserDefaults`, plists, files or the bundle.** `UserDefaults` is an unencrypted plist.
- **Give every Keychain item the class `kSecAttrAccessibleWhenUnlockedThisDeviceOnly` by default.** Use `AfterFirstUnlockThisDeviceOnly` only when background work must read the item while locked, and never omit `kSecAttrAccessible` or use the deprecated `kSecAttrAccessibleAlways` classes.
- **Share Keychain items between the app, extensions and helpers with the same `keychain-access-groups` entry on every target.** An App Group (`com.apple.security.application-groups`) shares files and preferences, not Keychain items.
- **Gate high-value secrets with `SecAccessControl` (`.biometryCurrentSet` or `.userPresence`) and `LAContext`;** biometry unlocks a Keychain item, it is not a boolean check.

## Critical — Permissions and privacy manifest

- **Add an `Info.plist` usage string for every protected resource you touch, or the app crashes on access.** Say what the app does with the data ("needs access" alone is rejected). A sandboxed Mac app also needs the matching entitlement, or access is denied silently.
- **Ask for a permission at the point of use, never in a batch at launch.** On denial, degrade the feature, explain, and link to Settings (`UIApplication.openSettingsURLString`, or an `x-apple.systempreferences:` URL on macOS); re-check the status when the scene becomes active, never re-prompt in a loop, and never gate unrelated features on consent (App Review 5.1.1(iv)).
- **Prefer APIs that need no permission:** `PhotosPicker` instead of photo-library access, `PasteButton` instead of reading the pasteboard in code (which prompts), and the contacts picker or limited access (iOS 18+) instead of full contacts.
- **Ship a `PrivacyInfo.xcprivacy` that declares every required-reason API you call with an approved reason code, and require one from every third-party SDK.** The often-missed categories are `UserDefaults`, file timestamps, system boot time, disk space and active keyboards; SDKs on Apple's commonly-used list must also be signed. Xcode does not check this; the upload fails (ITMS-91053).
- **Declare `NSPrivacyCollectedDataTypes`, `NSPrivacyTracking` and `NSPrivacyTrackingDomains` (tracking domains are blocked until the user allows tracking),** and keep the App Store privacy label in sync with the aggregated privacy report from the archive in Xcode Organizer.

## Critical — Sign-in, transport and incoming links

- **Run third-party sign-in through `ASWebAuthenticationSession` with PKCE, never an embedded `WKWebView`.**
- **Never override server-trust validation, such as a `URLSessionDelegate` that accepts any trust to allow self-signed certificates.** Pin only when you control both ends and can change pins without an app release: pin a CA (intermediate) key's SPKI hash via `NSPinnedDomains` (`NSPinnedCAIdentities` or `NSPinnedLeafIdentities`, iOS 14+) or TrustKit, always ship a different backup pin, and never use trust-on-first-use or let users bypass a failure.
- **Treat every incoming URL as untrusted input:** validate the host, path and parameters, never run an action (purchase, delete, sign out) from a link without user confirmation, and handle `.onOpenURL` once at the root, parsing into route values.

## Critical — Signing

- **Never let signing files (`.p12`, `.p8`, `.mobileprovision`) or Apple ID passwords be committed.** CI signs with an App Store Connect API key (`.p8`, Key ID, Issuer ID) stored as CI secrets, through `xcodebuild -allowProvisioningUpdates -authenticationKeyPath … -authenticationKeyID … -authenticationKeyIssuerID …`, Xcode Cloud or fastlane `match`, with a temporary keychain on the runner that is deleted after the job.
- **Release builds never carry `com.apple.security.get-task-allow`, which marks a build debuggable;** the notary service rejects it and well-built XPC services reject callers that carry it. Change capabilities only in the target's Signing & Capabilities and review `.entitlements` diffs like code.

## Major — Baseline and app structure

- **Build with Xcode 27 and the iOS 27 or macOS 27 SDK; the SDK version is not the deployment target.** Uploads have needed Xcode 26 and the 26 SDKs since 2026-04-28; from April 2027 iOS and iPadOS uploads need Xcode 27 and the iOS 27 SDK (no macOS floor was announced at the time of `last_reviewed`). Never bump an existing deployment target as a side effect.
- **Decide the platform before applying a platform shelf:** iOS when `SDKROOT = iphoneos`, the file sits under `ios/`, or the code imports `UIKit`, `ActivityKit` or `WidgetKit`; macOS when `SDKROOT = macosx` or the code imports `AppKit`. In a multiplatform target, apply each shelf to its own `#if os(...)` branch.
- **Use the SwiftUI app lifecycle: one `@main struct …: App`, never `main.swift`, `@UIApplicationMain`, `@NSApplicationMain` or `NSApplication.main()` in new app code.** Keep the delegate adaptor a thin bridge for what SwiftUI cannot do (lists on the platform shelves); business logic lives elsewhere.
- **Keep `App.init` and the launch callbacks cheap:** register what must exist, return, and defer large loads, eager singleton graphs and startup network calls to a lazy `.task` on the view that needs them. Keep third-party dynamic frameworks few (static or lazily loaded) to cut dyld time before `main()`, and measure with the App Launch template or `XCTApplicationLaunchMetric`.
- **Never block the main actor with network calls (`Data(contentsOf:)` on a remote URL), large file reads, unbounded `JSONDecoder` work or unbounded SwiftData/Core Data fetches.** A `Task {}` inherits the caller's actor, priority and task-locals, so one created on the main actor (like any declaration under Default Actor Isolation = MainActor) runs there: move heavy synchronous work into a `@concurrent` function, do not reach for `Task.detached` by default (it drops cancellation and priority inheritance), and never call `DispatchSemaphore.wait()` on the main thread.

## Major — State and data

- **Use `@Observable` (iOS 17+, macOS 14+) instead of `ObservableObject` and `@Published` view models in new code, and inject shared objects with `.environment(model)` and `@Environment(Model.self)`, not `@EnvironmentObject`.** `@StateObject` and `@ObservedObject` are legacy, needed only for `ObservableObject` types on older targets. Outside SwiftUI, stream changes with `Observations { model.value }` (iOS 26+, macOS 26+).
- **Only the view that creates an `@Observable` object holds it in `@State`;** every other view takes a plain `let`, `@Bindable`, or the environment, because re-wrapping in `@State` resets or duplicates it.
- **In Xcode 27, `@State` is a macro that creates its default value lazily, once per view lifetime, back to iOS 17 and macOS 14.** Give the property either a default value or an assignment in `init`, never both (a compile error). Keep `@Observable` initializers free of side effects anyway and do one-time setup in `.task`.
- **Keep `body` pure and read only what it needs:** no side effects or allocations (formatters are the usual offender), and no `print(model)` or whole-object reads that defeat per-property invalidation.
- **Give `List` and `ForEach` stable identity;** unstable `Identifiable` IDs (or `id: \.self` on mutable data) are the top list correctness and performance bug.
- **Default to SwiftData for new local-first or single-user iCloud apps; choose Core Data (or GRDB) for CloudKit sharing, complex versioned migrations, a multi-window `NSPersistentDocument` document-based app (Core Data's document integration is far more mature), fine-grained document undo, or proven speed at scale.** SwiftData's `willMigrate`/`didMigrate` hooks do not run in CloudKit-synced stores, custom `MigrationStage` is fragile, and `ModelContext.undoManager` is opt-in and young; benchmark both on the real workload.
- **Confine Core Data contexts:** touch a context and its objects only inside `perform`/`performAndWait`, use `viewContext` on the main thread only, and pass an `NSManagedObjectID` or a `Sendable` snapshot across actors, never an `NSManagedObject`.
- **CloudKit-synced models (SwiftData or `NSPersistentCloudKitContainer`) use optional or defaulted attributes only and no unique constraints, and the development schema is promoted to production before sync ships,** or sync silently breaks.

## Major — Text and formatting

- **Make the String Catalog (`.xcstrings`) the single source of user-facing strings, routing each through `String(localized:comment:)` with translator context.** Catalogs replace `.strings` and `.stringsdict` and extract keys at build time. Never leave hardcoded English literals in UI or build sentences by string concatenation or `count == 1 ? "item" : "items"`; put the whole sentence in the catalog with plural variants.
- **Format user-facing dates, numbers, currency and lists with `FormatStyle` / `.formatted()`, never `String(format:)`.** Keep wire formats (persistence, network, file names) locale-independent with ISO 8601 or `en_US_POSIX`, and never parse a UI string back into data.
- **Cache `DateFormatter` and `NumberFormatter`; never create one in `body`, a row builder or a loop.** `FormatStyle` values are cheaper.
- **Test under a pseudo-language and a right-to-left language before real translations exist** (scheme options, `-AppleLanguages (ar)`, `-AppleLocale ar_SA`): they surface hard-coded strings, truncation under 30–40% text expansion, and left/right layout that should be leading/trailing. Check number and date rendering in a non-US locale such as `de_DE`.

## Major — Accessibility

- **Give icon-only buttons an `.accessibilityLabel`, hide decorative images (`Image(decorative:)` or `.accessibilityHidden(true)`), and make custom controls implement the accessibility protocol (role, traits, value and actions, not just a label) with a full keyboard navigation path:** `.isButton`/`.isSelected`, `.accessibilityValue` and `.accessibilityAdjustableAction` in SwiftUI, `NSAccessibilityProtocol` in AppKit.
- **Use text styles or `Font.custom(_:size:relativeTo:)`, never fixed point sizes for text, and scale metrics next to text with `@ScaledMetric`.** At accessibility sizes switch horizontal layouts to vertical (`ViewThatFits` or `dynamicTypeSize.isAccessibilitySize`), and avoid fixed heights and `.lineLimit(1)` around body text.
- **Honour Reduce Motion, Reduce Transparency and Increase Contrast, and check every screen under them:** animate with `withAnimation` on state changes rather than `.animation` without a value, cross-fade instead of slide or zoom, and expect glass to turn opaque.
- **Run `performAccessibilityAudit()` on each key screen in UI tests and in CI, and audit each screen with Accessibility Inspector.** Suppress a finding only with a filter closure that names the issue type and element, plus a comment saying why.
- **Disable a button during its async work and show progress in place; never allow a double submit.**

## Major — Liquid Glass and previews

- **Let system bars, toolbars, sidebars, sheets and menus adopt Liquid Glass; do not add backgrounds, blurs, `toolbarBackground` colours, or sheet backgrounds and corner radii that fight it.** Custom-drawn chrome does not adopt it, so audit every screen after an SDK bump.
- **Use custom glass only for the floating navigation and control layer (`.glassEffect()` with neighbours in a `GlassEffectContainer`, or `.buttonStyle(.glass)` / `.glassProminent`),** never on content, cards, list rows or other glass. Below a 26 deployment target, gate it with `#available` and fall back to materials.
- **Use the `#Preview` macro, never `PreviewProvider`.**
