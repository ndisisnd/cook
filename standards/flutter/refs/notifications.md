---
last_reviewed: 2026-12-16
---

# Flutter Notifications

Push messages with `firebase_messaging` and local notifications with `flutter_local_notifications`.

## Critical — Handlers for every app state

- **Handle all lifecycle states**: `FirebaseMessaging.onMessage` in the foreground (show a local notification yourself), `onMessageOpenedApp` when a tap opens the app from the background, and `getInitialMessage()` at startup when a tap launched a terminated app. A missing `getInitialMessage()` loses the "open from terminated" case.
- **Register a background handler with `FirebaseMessaging.onBackgroundMessage(handler)` before `runApp`.** The handler must be a top-level function annotated `@pragma('vm:entry-point')`. Without it, data messages that arrive while the app is in the background or terminated are never processed.

## Major — Payloads

- **Validate every notification payload before navigating.** Treat `message.data` as untrusted input, check the route and IDs, and ignore anything unknown.
