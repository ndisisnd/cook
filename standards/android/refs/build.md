---
last_reviewed: 2026-12-27
---
# Android builds

Read this for Gradle files, R8 rules and signing.

## Critical — Release builds

- **Turn on R8 for release builds.** From Android Gradle Plugin 9.3, write `optimization { enable = true }` in the release build type of a new project, and put your own rules in `src/main/keepRules/*.keep`. In older versions, or where the older form is in use, write `isMinifyEnabled = true`, `isShrinkResources = true` and `proguard-android-optimize.txt`. Do not mix the two. Then run the release build on a device, because code that uses reflection can break only there.
- **Keep R8 rules narrow.** Name the class or annotation that needs one. When reflection creates the class, write `-keep class A { <init>(); }`, because plain `-keep class A` no longer keeps the constructor from version 9. Never add `-dontobfuscate`, `-dontshrink` or `-keep class ** { *; }` to fix a crash.
- **Never commit a keystore or its passwords.** Read them from CI secrets or from a local file that Git ignores. Never sign a release with the debug key.
- **Keep `debuggable` off in release builds.**
- **Raise `versionCode` for every upload, and keep the R8 `mapping.txt` of each release.** Without it, crash reports cannot be read.

## Major — Gradle files

- **Check that the Gradle, Android Gradle Plugin, Kotlin and KSP versions work together before you change one.** Read the version table in the official release notes, and do not guess.
- **Keep versions in `gradle/libs.versions.toml`, and Compose versions in the Compose BOM.** With the BOM, write no version on each Compose library. A new BOM can need a higher `compileSdk`, which does not change `targetSdk`.
- **Apply the Compose compiler plugin `org.jetbrains.kotlin.plugin.compose`, at the same version as Kotlin.** Remove `composeOptions { kotlinCompilerExtensionVersion }`.
- **With Android Gradle Plugin 9, use its built-in Kotlin, and apply the separate plugin `com.google.devtools.ksp` for code generators.** Version 9.5 brings Kotlin 2.2.10 unless another plugin raises it (see `./gradlew buildEnvironment`). `org.jetbrains.kotlin.kapt` does not work there. Without KSP support, use `com.android.legacy-kapt`.
- **Use `implementation`, not `api`, unless the type is part of the module's public interface.**
- **Do not raise `minSdk` or `targetSdk` as a side effect.** Both change how the app behaves, so ask the user.
