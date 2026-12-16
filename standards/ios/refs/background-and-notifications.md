---
last_reviewed: 2026-12-16
---

# iOS Background Work and Notifications

Depth for background tasks, transfers, push, Live Activities, widgets and App Intents.

## Critical — Background tasks

- **Set an `expirationHandler` that cancels the work and saves partial progress, and always call `setTaskCompleted(success:)`.** The system decides when and whether a task runs, so make every task skippable and idempotent.
- **List every identifier in `BGTaskSchedulerPermittedIdentifiers`, register handlers before `didFinishLaunching` returns, and reschedule the next refresh inside the handler.**

## Major — Background tasks and transfers

- **Pick the right kind: `BGAppRefreshTask` for a refresh of about 30 seconds (`.backgroundTask(.appRefresh("id"))`), `BGProcessingTask` for minutes of deferrable work (set `requiresExternalPower` and `requiresNetworkConnectivity` when true), and `BGContinuedProcessingTask` (iOS 26+) for user-started work that shows system progress UI and must report progress.**
- **Never use `beginBackgroundTask` as a general background mechanism; it buys seconds to finish work started in the foreground.**
- **A background `URLSession` (`URLSessionConfiguration.background(withIdentifier:)`) runs file-based upload and download tasks only.** Recreate it with the same identifier at launch, store the completion handler from `handleEventsForBackgroundURLSession`, and call it after `urlSessionDidFinishEvents`.

## Major — Push and notifications

- **Set `UNUserNotificationCenter.current().delegate` before launch finishes, or taps on notifications that launched the app are lost.**
- **Authenticate APNs with a token-based `.p8` key (key ID and team ID), not certificates, and send the device token to the server on every launch,** since it changes on reinstall, restore and OS updates.
- **Set `apns-push-type` on every request (`alert`, `background`, `liveactivity`) and `apns-priority: 5` for background pushes.** Silent pushes (`content-available: 1`) are throttled and never guaranteed, so never use them for correctness-critical sync.
- **Keep payloads under 4 KB by sending IDs, not content; fetch content in the app or a Notification Service Extension.** Group with `threadIdentifier`, add actions with `UNNotificationCategory`, and route notification deep links through the shared URL parser.

## Major — Live Activities, widgets and App Intents

- **Set `NSSupportsLiveActivities = YES` and check `ActivityAuthorizationInfo().areActivitiesEnabled` before starting an activity.** Keep content state under 4 KB and send the full state with every update; server updates use `apns-push-type: liveactivity` (push-to-start since iOS 17.2), and frequent updates need `NSSupportsLiveActivitiesFrequentUpdates` and still face a budget.
- **Widgets render snapshots from a timeline and do not run code continuously: provide `placeholder`, `getSnapshot` and a timeline with a sensible reload policy.** The reload budget is limited, so call `WidgetCenter.shared.reloadTimelines(ofKind:)` after data changes instead of using short timelines.
- **Share widget data through an App Group container (`UserDefaults(suiteName:)` or a shared SwiftData or SQLite store), and never network-fetch inside the widget view.** Interactive widgets (iOS 17+) use `Button` or `Toggle` with an `AppIntent`, control widgets (iOS 18+) use `ControlWidget`, and every declared family works, including Lock Screen accessory families and tinted or clear rendering.
- **Expose key actions as `AppIntent`s through an `AppShortcutsProvider`, and model content as `AppEntity` with an `EntityQuery`, keeping intent logic in code shared by the app, widgets and controls.** Intents that change data return a result dialog and respect `authenticationPolicy`.
