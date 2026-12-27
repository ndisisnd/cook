---
last_reviewed: 2026-12-27
---
# Android security

Read this for the manifest, intents, WebView, network settings and secrets.

## Critical — Components and intents

- **Write `android:exported` on every activity, service, receiver and provider, and make it `false` unless other apps must call it.** The activity with the `LAUNCHER` category must be `true`. Never set it to `true` to make an error go away. Protect an exported component with a permission, or treat all of its input as hostile.
- **Register a receiver in code with `RECEIVER_NOT_EXPORTED`, unless other apps must send to it.** Some system broadcasts, such as Bluetooth and telephony ones, reach only a receiver marked `RECEIVER_EXPORTED`: keep those in a separate receiver.
- **Create a `PendingIntent` with `FLAG_IMMUTABLE` and an explicit target.** Use `FLAG_MUTABLE` only for a feature that needs it, such as an inline reply, and always with an explicit component.
- **Never start an intent that came from another app inside an extra.** It can open your private screens. Build a new intent from checked values.
- **Check every value from an intent or a deep link before you use it.** Use verified App Links (`android:autoVerify="true"`) for links that carry a login or a token, because any app can claim a custom scheme.
- **Share files through `FileProvider` with narrow paths and a temporary read grant.** Do not share the root folder.

## Critical — WebView

- **Leave JavaScript off unless the page needs it, and load only `https` pages whose exact host is on your list.** Compare the parsed host. `startsWith` and `contains` can be tricked.
- **Never use `addJavascriptInterface` for a page that you do not control.** Use `WebViewCompat.addWebMessageListener` with exact origins, after you check `WebViewFeature.WEB_MESSAGE_LISTENER`, and add it before the page loads.
- **Never call `proceed()` in `onReceivedSslError`.**
- **Load bundled pages with `WebViewAssetLoader`, and keep file access off.** Never turn on `allowUniversalAccessFromFileURLs`.

## Critical — Secrets and storage

- **Assume that everyone can read the APK.** An API key in code, resources or `BuildConfig` is public. Restrict it on the provider's side, or keep it on your server.
- **Encrypt tokens with a key from the Android Keystore.** It uses secure hardware by itself, so do not require StrongBox without a strong reason. Expect the key to be missing after a restore on a new device. A key that requires user authentication is also lost when the screen lock is removed. Catch `KeyPermanentlyInvalidatedException`, delete the unreadable data, and ask the user to sign in again.
- **Exclude tokens and other private files from backup and device transfer** with `android:dataExtractionRules`, and with `android:fullBackupContent` for Android 11 and older. Write the exclusion in both `<cloud-backup>` and `<device-transfer>`, because a missing section copies everything. `allowBackup="false"` alone is not enough. Files in `getNoBackupFilesDir()` are never copied.
- **Do not log tokens or personal data, and add `FLAG_SECURE` to screens that show payment details or secrets.**
- **Tie a fingerprint check to a key.** Use `BiometricPrompt` with a `CryptoObject` for anything valuable, because a plain success callback can be bypassed on a modified device. Create that key so that it needs authentication for every use. Use Credential Manager for sign-in.

## Critical — Network

- **Do not allow cleartext traffic for the whole app.** List a single development host in the network security config if you need one.
- **Trust a test certificate only inside `<debug-overrides>`, never in the base config.** Never write a trust manager or a hostname check that accepts everything.
