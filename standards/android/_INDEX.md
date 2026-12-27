<!-- Hand-maintained routing index. Keep in sync with SKILL.md frontmatter. -->
# android Skills Index

## File Match (auto-check against the file you are editing)

| Skill | File pattern | Keywords |
| ----- | ------------ | -------- |
| **android** | `**/AndroidManifest.xml` | android, android app, androidx, jetpack compose, androidmanifest, viewmodelscope, collectasstatewithlifecycle, workmanager |
| android → compose ref | `content:androidx.compose` | jetpack compose, composable, recomposition, launchedeffect, lazycolumn |
| android → security ref | `**/AndroidManifest.xml`, `**/res/xml/**`, `content:android.webkit`, `content:androidx.webkit`, `content:PendingIntent`, `content:android.security`, `content:androidx.biometric`, `content:registerReceiver` | webview, pendingintent, keystore, exported, deep link, app link, biometric, token |
| android → build ref | `**/build.gradle`, `**/build.gradle.kts`, `**/settings.gradle.kts`, `**/libs.versions.toml`, `**/*.pro`, `**/keepRules/*.keep` | r8, proguard, gradle, agp, signing, keystore, release build |
| android → platform-and-play ref | `**/AndroidManifest.xml`, `content:targetSdk` | target sdk, targetsdk, play store, google play, edge-to-edge, predictive back, 16 kb |

> Load `<SKILLS>/android/SKILL.md` for a native Android file. `cook_route.is_android_file` decides: the manifest, `res/` files, R8 rules, code that imports `android.` or `androidx.`, and Kotlin or Java in a module that uses the Android Gradle plugin. Shared multiplatform code (`commonMain`, `iosMain`) stays out, and so do the Gradle files of a Flutter or React Native app.
> Load `<SKILLS>/android/refs/compose.md` for Compose, `<SKILLS>/android/refs/security.md` for the manifest, intents, WebView and secrets, `<SKILLS>/android/refs/build.md` for Gradle and R8, and `<SKILLS>/android/refs/platform-and-play.md` for a new target version or a release.
> The bare word "android" does not load this shelf in a web, Flutter or React Native project unless a native file is touched. Never add compose, activity, intent, room, fragment or manifest as vocabulary aliases.
