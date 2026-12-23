---
last_reviewed: 2026-12-23
---
# Event Tracking
Rules for product analytics from any vendor or in-house, on web, server and mobile. Experiments live in [feature-flags.md](feature-flags.md), and error tools in [monitoring.md](monitoring.md).

## Critical — Consent
- **Follow the project's stated consent decision, and never make the legal call yourself.** Whether consent is needed varies by country. If nothing is stated, leave tracking off by default and tell the user the decision is still open.
- **Where consent is required, hold back the SDK's start, not only your event calls.** Starting an SDK can already set cookies, create a device ID or send automatic events. Either start it after consent, or start it in its documented opted-out mode. Google's advanced consent mode still sends signals while consent is denied, so use it only if the project chose it.
- **Handle refusal and withdrawal everywhere.** An opt-out in the client does not stop events sent by your server, so check the user's choice there too. Some SDKs forget the opt-out on restart, so apply the saved choice at every launch.

## Critical — Mobile consent
- **Where consent is required, turn off automatic start or collection in the app's native configuration, then enable it in code after consent.** Some SDKs start before your code runs. For Firebase Analytics, set `FIREBASE_ANALYTICS_COLLECTION_ENABLED` to `NO` in `Info.plist` and `firebase_analytics_collection_enabled` to `false` in `AndroidManifest.xml`, then call `setAnalyticsCollectionEnabled(true)`. For other SDKs, pass the opt-out option at setup, because tracking is often on by default.
- **Do not treat Apple's App Tracking Transparency prompt as analytics consent.** It covers the advertising identifier and linking data with other companies' data for advertising, or sharing it with data brokers. Neither answer to it settles whether your own analytics may run. The tracking rules are in the `ios` shelf's `refs/privacy-and-accounts.md`.
- **When you add or change an SDK, tell the user which store declarations to review.** Apple's privacy manifest and privacy labels, and Google Play's Data safety form, must cover data that SDKs collect.

## Critical — Personal data and identity
- **Send an allow-list of properties, never a whole object or form.** Remove personal data from URLs, including the path and query string, and from page titles. Check what automatic capture and session replay collect, because they bypass your allow-list.
- **Identify people by a stable internal ID, never by email, and clear the identity on logout.** Use the SDK's own method: most have `reset()`, while Google Analytics expects a real `null` user ID at sign-out. Never identify with a placeholder string such as `"null"`, `"guest"` or `"system"`, because it merges many people into one.

## Major — Correct counts
- **Give each logical event one sender.** Sending it from both browser and server usually counts it twice.
- **If you send or retry events yourself, create the event ID once and reuse it on every retry.** Keep the timestamp and user the same too, because some vendors match on them. Deduplication differs by vendor and may be time-limited; Google Analytics documents it only for purchases, by `transaction_id`.
- **Record business facts, such as a payment or signup, on the server after the write commits.** Clicks and screen views come from the client, where blockers and lost connections make counts partial.
- **In React, send user actions from the event handler, not an effect.** Use an effect only for "this was shown", and do not add a workaround for the double call in development.
- **Keep event names as constants in one typed module, in the project's existing style.** Never build a name from a variable; put the changing part in a property.

## Major — Delivery
- **Tracking must never break or delay the user's action.** Catch its failures, and do not make the interface wait for it.
- **In browsers, send what is left when `visibilitychange` reports `hidden`, never on `unload`.** Mobile browsers often skip `unload`.
- **In serverless code, flush before the function freezes.** Pass the flush to the platform's `waitUntil`, or await it with a time limit. On Cloudflare Workers, send events that must not be lost to a Queue instead.
