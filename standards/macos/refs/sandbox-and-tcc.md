---
last_reviewed: 2026-12-16
---

# macOS Sandbox, Hardened Runtime, TCC and XPC

Depth for entitlements, runtime exceptions, TCC grant paths, code-signing gotchas and XPC. Keychain and usage-string rules live in `apple/SKILL.md`.

## Critical — Hardened runtime exceptions

- **Add a `com.apple.security.cs.*` exception only for a documented need.** The hardened runtime, required for notarization, blocks code injection, `DYLD_*` variables, unsigned executable memory and debugger attachment by default. Prefer `allow-jit` (script engines) over `allow-unsigned-executable-memory`, and never ship `allow-dyld-environment-variables` or `disable-executable-page-protection`, which reopen dylib injection or remove W^X. `disable-library-validation` lets the process load code not signed by your Team ID: it is needed for real plugin hosts, lets any signed code load, and is generally disallowed in Mac App Store builds.

## Critical — XPC services

- **Validate the XPC caller, not its PID, which is reusable after the process exits.** Build a `SecTask` from the connection's audit token and call `SecTaskValidateForRequirement`, or use `NSXPCConnection.setCodeSigningRequirement(_:)` (macOS 13+; `xpc_connection_set_peer_lightweight_code_requirement` on 14.4+), pinned to Team ID, bundle ID and minimum version, not any Apple-signed binary.
- **Refuse callers that lack the hardened runtime or carry `cs.disable-library-validation`, `cs.allow-dyld-environment-variables` or `get-task-allow`,** because those make the client injectable. Build and sign the client and service under the same Team ID unless a cross-vendor trust reason exists.

## Major — TCC grant paths

- **Add exactly one usage-description string per TCC-gated resource you request, matching the entitlement and API you actually call;** App Review rejects mismatches.

| Resource | Info.plist key | Sandbox entitlement (`com.apple.security.…`) |
|---|---|---|
| Camera | `NSCameraUsageDescription` | `device.camera` |
| Microphone | `NSMicrophoneUsageDescription` | `device.microphone` and `device.audio-input` |
| Contacts | `NSContactsUsageDescription` | `personal-information.addressbook` |
| Calendars (macOS 14+) | `NSCalendarsFullAccessUsageDescription` or `NSCalendarsWriteOnlyAccessUsageDescription` | `personal-information.calendars` |
| Reminders (macOS 14+) | `NSRemindersFullAccessUsageDescription` | `personal-information.calendars` (shared TCC service) |
| Location | `NSLocationUsageDescription` | `personal-information.location` |
| Photos | `NSPhotoLibraryUsageDescription` | `personal-information.photos-library` |
| Bluetooth | `NSBluetoothAlwaysUsageDescription` | `device.bluetooth` |
| Automation | `NSAppleEventsUsageDescription` | `automation.apple-events` (the first Apple-event dialog is the grant) |

- **Accessibility API, Screen Recording and Input Monitoring prompt from code but the user grants them in System Settings, usually followed by a relaunch.** Check with `AXIsProcessTrusted()` and prompt once with `AXIsProcessTrustedWithOptions` (`kAXTrustedCheckOptionPrompt`); use `CGPreflightScreenCaptureAccess()` and `CGRequestScreenCaptureAccess()` (which gate ScreenCaptureKit); use `IOHIDCheckAccess` and `IOHIDRequestAccess` with `kIOHIDRequestTypeListenEvent`.
- **Full Disk Access (`kTCCServiceSystemPolicyAllFiles`) has no prompt API: detect the denial and deep-link with an `x-apple.systempreferences:` URL.**

## Major — Code-signing gotchas

- **Never modify or re-sign a bundle after signing:** macOS checks bundle hashes at launch, and ad-hoc re-signing or hand-editing invalidates the signature and can silently reset TCC grants.
- **Test Gatekeeper with a quarantined copy:** Gatekeeper runs only on files carrying the `com.apple.quarantine` attribute (browser download, AirDrop), so an app built locally or copied with `cp` skips it regardless of notarization.
