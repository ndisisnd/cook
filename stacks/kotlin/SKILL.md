---
name: cook-kotlin
description: How to check, silence and add things in this Kotlin or Android project, where the cook kotlin stack is installed. The coding rules themselves are in cook's kotlin and android shelves.
targets: "Kotlin 2.2+ (written against 2.5) · Gradle 9 · Android Gradle Plugin 9 · cook stack: ktlint 2, ast-grep 0.51"
last_reviewed: 2026-12-27
---
# Kotlin checks in this project

- **After each edit** the security floor in `.cook/kotlin/` runs on that file, and ktlint where this project uses it. Fix formatting with `ktlint -F <file>`.
- **At the end of a turn** Gradle compiles the code. In an Android project it runs Android Lint, which compiles too. ktlint, detekt, ktfmt and Spotless run when the project's build has them. The first run can take minutes: a time-out is not a pass.
- **Tests do not run by themselves.** Run `./gradlew test`, or one class with `--tests "pkg.ClassName"`.
- **Android Lint prints only its first problem.** The full list is in `build/reports/lint-results-<variant>.txt` of the module.

## Rules

1. **Fix the code, never the settings.** `.editorconfig`, `lint.xml`, `detekt.yml`, every baseline file, the Gradle wrapper and `gradle.lockfile` are protected. You may edit `build.gradle.kts`, but never add `abortOnError = false`, `ignoreFailures = true` or a disabled check to it.
2. **Never create or regenerate a baseline.** It hides every problem that exists at that moment. Ask the user.
3. **Silence a check on the smallest item, with a comment that says why:** `@Suppress("UNCHECKED_CAST") // checked by the type tag above`. Never write `@file:Suppress`.
4. **Replace `!!` with a real decision:** `?: return`, `?: error("why")`, or `requireNotNull(x) { "why" }`.
5. **Do not get past an ignored-result warning with `val _ =`.** Use the result, or say why it does not matter.
6. **Add a library in `gradle/libs.versions.toml`** when the project has one, after checking its exact name and latest stable version. Do not invent a version.
7. **Use plain `detekt` for nothing.** It skips every rule that needs types. Use `detektMain`.
8. **Never add `@Disabled` or `@Ignore`, or weaken an assertion, to make a test pass.**
