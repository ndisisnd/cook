---
name: android
description: Native Android app standards. Use when writing or reviewing an Android app or library — activities, ViewModels, saved state, Jetpack Compose, the manifest, intents, WebView, permissions, storage, background work, release builds and Play Store requirements. Kotlin language rules load from the kotlin shelf.
metadata:
  targets: "compile API 37 · target API 36–37 · Android Gradle Plugin 9.5 · Compose BOM 2026.12"
  last_reviewed: 2026-12-27
  triggers:
    files:
      - '**/AndroidManifest.xml'
    keywords:
      - android app
      - jetpack compose
      - androidmanifest
---

# Android

This shelf covers native Android apps and libraries. Kotlin and coroutine rules are in the `kotlin` shelf. Compose, security, build files, and platform and Play Store rules each have a ref.

## Tools first

Run `./gradlew :<module>:lintDebug` and `./gradlew :<module>:testDebugUnitTest`, with the module and build variant that you changed, and fix what they report. Android Lint already checks missing permissions, API levels, exported components and unsafe TLS code. Never add `tools:ignore`, `@SuppressLint` or a lint baseline entry to pass a check without a reason beside it.

## Critical — State that survives

- **Expect the system to end the app's process whenever it is in the background, and restore what the user would miss.** Use `rememberSaveable` for small interface state, and `SavedStateHandle` in a ViewModel. A ViewModel survives rotation, but not the end of the process. Save IDs and typed text there, not large objects or lists.
- **Never keep an `Activity`, `Fragment`, `View` or activity `Context` in a ViewModel, singleton or static field.** It leaks the whole screen. Use the application context where one is needed.
- **Collect flows with `collectAsStateWithLifecycle()` in Compose, or inside `repeatOnLifecycle(Lifecycle.State.STARTED)` in Views.** Otherwise the app keeps working while nobody sees it.
- **Give each screen one read-only `StateFlow` of its state.** When the state comes from flows in the data layer, build it with `stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), initial)`. Otherwise change a private `MutableStateFlow` with `update { }`. The interface sends events up and never changes state itself.

## Critical — Stored data

- **Keep the user's data when the database changes.** Write a Room migration, export the schema and test the migration. Never use `fallbackToDestructiveMigration` for data that cannot be downloaded again.
- **Do not store tokens or keys in plain preferences, files or `BuildConfig`.** Anyone can read what is inside an APK. The details are in `refs/security.md`.
- **Never do disk, database or network work on the main thread.** A blocked main thread shows the "app isn't responding" dialog.

## Major — Background work

- **Use WorkManager for work that must finish after the user leaves**, and make it safe to run twice. A coroutine in `viewModelScope` stops with the screen.
- **Use a foreground service only for work that the user can see, such as playback or navigation.** Declare its type and the matching permission in the manifest. The system limits how long some types may run.
- **Use WorkManager or an inexact alarm unless a feature that the user sees needs an exact time.** Declare `USE_EXACT_ALARM` only in an alarm, timer or calendar app. Other apps use `SCHEDULE_EXACT_ALARM`, which the user can refuse or take back, so check `canScheduleExactAlarms()` first.

## Major — Permissions

- **Ask for a permission when the user starts the feature that needs it, with `ActivityResultContracts.RequestPermission`.** Keep the rest of the app working after a refusal, and do not ask again and again.
- **Prefer an API that needs no permission:** the photo picker for images, the system file picker for documents, the Contact Picker for contacts, and approximate location where it is enough.
- **Check a library's merged manifest.** A dependency can add permissions that the user and the Play Store will see.

## Major — Structure and interface

- **Put data access in repositories, and keep Android classes out of business logic**, so that it can be tested without a device.
- **Pass IDs between screens, not whole objects.** The receiving screen loads the data itself.
- **Put user-visible text in `strings.xml`, with `<plurals>` for counts.**
- **Make every control at least 48 dp, with a description for a screen reader, and let text grow with the system font size.** Decorative images take a null description.
- **Lay out from the space that the window has, not from the device type or rotation.** Large screens and split screen resize the app at any time.

## Major — Write current Android

- **Check the version that the project uses before you change an API.** Do not migrate an existing app unasked.

| Older code | Current code for new work |
|---|---|
| plugin `org.jetbrains.kotlin.android` | remove it: Android Gradle Plugin 9 has Kotlin built in (keep it if the project sets `android.builtInKotlin=false`) |
| `SharedPreferences` | DataStore |
| `EncryptedSharedPreferences` (deprecated) | DataStore with `androidx.datastore:datastore-tink`, and its master key in the Android Keystore |
| `androidx.room` | `androidx.room3`, which needs KSP, coroutines and a `SQLiteDriver` |
| Navigation 2 in a new Compose app | Navigation 3 |
| `hiltViewModel` from `androidx.hilt.navigation.compose` | `androidx.hilt.lifecycle.viewmodel.compose` |
| `onBackPressed()` | `OnBackPressedDispatcher` or a Compose back handler; not called on Android 16 and later when targeting API 36 |
| `startActivityForResult`, `requestPermissions` | the Activity Result API |
| `AsyncTask`, `IntentService` | coroutines, WorkManager |
| Accompanist libraries | the Compose or AndroidX version, where one exists |
