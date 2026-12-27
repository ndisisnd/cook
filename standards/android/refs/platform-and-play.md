---
last_reviewed: 2026-12-27
---
# Platform versions and the Play Store

Read this when you change `targetSdk`, the manifest or a release. These facts were checked on `last_reviewed`. Check them again before you rely on a date.

## Critical — Play Store requirements

- **Target API 36 or higher in new apps and updates.** This has applied since 31 August 2026. Wear OS and Android Automotive OS need API 35. Android TV and Android XR need API 34.
- **Target at least API 35 in an app that you no longer update.** Otherwise new users on newer Android versions cannot find it. The minimum is 34 for Wear OS and Android XR, 33 for Android TV, and 32 for Android Automotive OS.
- **Support 16 KB memory pages if the app contains native code and targets Android 15 or later.** This includes native code inside libraries. From 1 February 2027, the Play Store blocks updates that do not.
- **Ask for `READ_CONTACTS` only if the system Contact Picker is not enough.** For apps that target API 37, the Play Store enforces this from 27 January 2027 and wants a declaration.
- **Keep the Data safety form true.** When you add an SDK, a permission or a new kind of data, tell the user that the form may need a change.
- **Let users delete their account inside the app and on a web page, if they can create one.**

## Critical — What changes when you target API 36

- **Draw behind the system bars and handle the insets.** The app is always edge to edge, and the opt-out no longer works. Remove `windowOptOutEdgeToEdgeEnforcement`, because it still takes effect on Android 15 devices.
- **Move back handling to the back APIs.** On Android 16 and later, predictive back is on, and neither `onBackPressed()` nor `KEYCODE_BACK` arrives.
- **Support every size and rotation.** On screens at least 600 dp wide at their smallest width, the system ignores orientation, aspect ratio and resize limits. Games are exempt. The opt-out stops working at API 37.

## Major — What changes when you target API 37

- **Ask for `ACCESS_LOCAL_NETWORK` before you talk to devices on the user's network**, unless a system picker does the job without it. Do not add it while the app targets API 36 or lower.
- **Expect certificate transparency checks on by default.** A server fails when its publicly trusted certificate is not in the public logs. Fix the certificate. A domain that trusts your own bundled certificate is not checked.
- **Read one-time codes with SMS Retriever or SMS User Consent.** Messages that contain a code are withheld from other apps for three hours.
- **Play audio in the background only from a foreground service.**
- **Make native libraries that you load with `System.load()` read-only, and do not change `static final` fields by reflection.**
- **Test on a device that runs that Android version before you raise `targetSdk`.** Read the official behaviour changes for each version that you skip.

## Major — Older versions

- **Guard an API newer than `minSdk` with `Build.VERSION.SDK_INT`, or use the AndroidX version.**
- **Ask for `POST_NOTIFICATIONS` on Android 13 and later, after the user has seen why notifications help.**
