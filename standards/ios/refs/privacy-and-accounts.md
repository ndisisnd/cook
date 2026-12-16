---
last_reviewed: 2026-12-16
---

# iOS Privacy, Tracking and Accounts

Depth for App Tracking Transparency, data protection, sign-in and account deletion. Keychain, permission prompts, the privacy manifest, OAuth and transport rules live in `apple/SKILL.md`.

## Critical — Tracking

- **If tracking is not authorized, do not track by any means, including through SDKs; fingerprinting is forbidden regardless of consent.** Tracking means linking user or device data with other companies' data for ads or measurement, or sharing it with data brokers; it includes the IDFA.
- **Call `ATTrackingManager.requestTrackingAuthorization` only while the app is active; earlier calls fail silently.**

## Major — Data protection and integrity

- **Protect sensitive files with `FileProtectionType.complete`, and exclude caches and re-downloadable data from backup (`isExcludedFromBackup`).** The default `completeUntilFirstUserAuthentication` is fine for non-sensitive data that background tasks read.
- **Hide sensitive UI in the app-switcher snapshot (`scenePhase == .inactive`) and on Lock Screen widgets, and set `requiresUserAuthentication = true` on Siri intents and Shortcuts that touch sensitive data.** Authenticate at deep-link landing screens.
- **Verify App Attest (iOS 14+) attestations and assertion counters on the server, and use `DeviceCheck` for persistent per-device flags.**

## Major — Sign-in

- **Offer passkeys first for new account systems (`ASAuthorizationPlatformPublicKeyCredentialProvider`, the `webcredentials:` associated domain, AutoFill-assisted requests), and give password fields the correct `textContentType` (`.username`, `.password`, `.newPassword`).**
- **Under guideline 4.8, an app with third-party or social login also offers an equivalent login that limits data collection to name and email, lets users keep their email private, and does not track without consent; Sign in with Apple satisfies it.**
- **With Sign in with Apple, check `getCredentialState(forUserID:)` on launch, observe revocation and sign the user out when revoked, and validate the identity token on the server.**

## Major — Account deletion

- **Make in-app account deletion easy to find (usually Settings, then Account) and have it remove the account and its personal data, not just deactivate it.** If legal retention applies, say what stays and why.
- **Confirm the destructive step, call Apple's token revocation endpoint for Sign in with Apple accounts, then sign out and clear Keychain items, caches and the App Group container.**
