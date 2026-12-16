---
last_reviewed: 2026-12-16
---

# iOS Distribution

Depth for upload requirements, builds, TestFlight and App Review. CI signing and entitlement rules live in `apple/SKILL.md`; generic CI rules in `global/refs/cicd.md`.

## Major — Upload requirements

- **Plan for the April 2027 SDK change: uploads have needed Xcode 26 and the iOS 26 SDK since 2026-04-28, and need Xcode 27 and the iOS 27 SDK from April 2027.** The minimum deployment target for uploads is iOS 13 and rises to iOS 15 in April 2027.
- **Set `ITSAppUsesNonExemptEncryption` in `Info.plist` so every build skips the export-compliance question.** `NO` is correct only when the app uses no encryption beyond Apple's OS-provided HTTPS/TLS.
- **Never ship a debug-only backend URL in an App Store build;** use separate bundle IDs or a staging build configuration.

## Major — Build and upload

- **Archive with `xcodebuild archive` and export with `xcodebuild -exportArchive` and an `ExportOptions.plist` (`method: app-store-connect`, `destination: upload`), or fastlane `upload_to_testflight`.** Keep build settings in `.xcconfig` files so diffs stay reviewable, and upload dSYMs to the crash reporter for every release build.
- **Give app extensions (widgets, notification service) their own bundle IDs and profiles under the app's ID prefix.**
- **Use phased release for production updates and pause it on a crash spike.**

## Major — App Review

- **Provide a working demo account and notes for any gated feature, and remove placeholder content and dead buttons (2.1).** A wrapped website is rejected (4.2).
- **Screenshots show the real app on current devices, with no prices or other platforms' names in the metadata (2.3).**
- **Sell digital goods and features through In-App Purchase unless a storefront-specific exception applies (3.1); the US and EU rules differ, so check the current guideline text before adding external purchase links.** Sign-in options and account deletion (4.8, 5.1.1) are in `refs/privacy-and-accounts.md`.
- **Keep the age-rating questionnaire, the privacy nutrition label and, for EU distribution, the DSA trader status current; stale answers block submission.**
