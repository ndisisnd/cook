---
name: kotlin
description: Kotlin standards for Android, server and multiplatform code. Use when writing or reviewing .kt files, Kotlin scripts or Gradle builds that use Kotlin — null safety, data classes, sealed types, errors, serialization, coroutines, Flow, Spring and Ktor.
metadata:
  targets: "Kotlin 2.5 (notes back to 2.2) · coroutines 1.11 · serialization 1.13 · Ktor 3.6 · Spring Boot 4.2"
  last_reviewed: 2026-12-27
  triggers:
    files:
      - '**/*.kt'
    keywords:
      - kotlin
      - ktor
      - stateflow
---

# Kotlin

This shelf covers the Kotlin language on any platform. Coroutines and Flow, tests, and servers (Spring and Ktor) each have a ref.

## Tools first

Compile and test through the Gradle wrapper: `./gradlew compileKotlin test`, or `./gradlew compileDebugKotlin testDebugUnitTest` in an Android module, or `./gradlew allTests` in a multiplatform module. Name the module (`:app:test`) in a large build. Then run the formatter and linter that the project already has: ktlint, ktfmt, Spotless or detekt. With detekt, run `detektMain` and `detektTest`, because plain `detekt` skips every rule that needs type information (multiplatform: `detektMainJvm` and `detektTestJvm`). Fix every new warning, since Kotlin reports real bugs as warnings.

## Critical — Null and Java values

- **Do not use `!!` to quiet the compiler.** Handle the null, return early with `?: return`, or use `requireNotNull(x) { "why it must be set" }` when a null is a bug.
- **Give every value from Java an explicit type, `String?` or `String`, where it enters Kotlin.** Kotlin cannot tell whether a Java value may be null, so a wrong guess crashes far from the cause. Use the nullable type unless the Java documentation or an annotation says otherwise.
- **Use `as?` and handle the null when a cast can fail.**

## Critical — Errors

- **Never swallow `CancellationException`.** `runCatching { }` and `catch (e: Exception)` around a suspend call catch it too, and cancelled work then carries on. Catch the specific exception, or rethrow it first: `catch (e: CancellationException) { throw e }`. An expired `withTimeout` throws one too, so a rethrown timeout can end a coroutine silently: use `withTimeoutOrNull` and handle the null when a timeout is an error.
- **Do not wrap code in `runCatching` or `getOrNull()` to make a failure disappear.** Handle the error, or let it reach a place that can.
- **Close files, streams and clients with `use { }`.**

## Critical — Untrusted data and secrets

- **Bind SQL values as parameters, and never build a query from a string template.** A template such as `"WHERE id = $id"` looks harmless and is an injection.
- **Never pass outside data to `ProcessBuilder("sh", "-c", ...)`.** Pass the program and each argument separately.
- **Never put a secret in a data class.** Its `toString()` prints every constructor property, even a private one. Use a normal class whose `toString()` hides the value.
- **Decide how JSON parsing treats unknown keys, missing values and nulls.** With kotlinx.serialization, use one shared `Json` instance. Set `ignoreUnknownKeys = true` when you read another service's data, so a new field does not break you. Do not log or return the parser's message, because it can contain the input.

## Critical — Silencing checks

- **Silence one check on the smallest item, and say why in a comment beside it.** Never add `@file:Suppress`, regenerate a detekt, ktlint or lint baseline, or turn off a rule or `allWarningsAsErrors` to pass a check.
- **Do not add `@OptIn` for an unstable API unasked.** Tell the user that it can change. The exception is `ExperimentalCoroutinesApi` for the functions that the refs name: opt in on the smallest item.

## Major — Types and data

- **List every case of your own sealed type or enum in a `when`, without `else`.** The compiler then points at each place that needs work when a case is added.
- **Know what a data class does.** `equals` ignores properties declared in the body, `copy()` is shallow, and `copy()` can skip rules that a factory function enforces. Use a normal class when those rules matter.
- **Expose read-only types:** `List`, not `MutableList`. They are only a view, so return `toList()` when the caller must not see later changes.
- **Use a `@JvmInline value class` for IDs that are easy to mix up**, such as `UserId` and `OrderId`.
- **Do not nest scope functions (`let`, `apply`, `run`, `also`, `with`).** Use a named variable or an `if`.

## Major — Build files

- **Change versions in `gradle/libs.versions.toml` when the project has one, and check that a version exists before you write it.** Never invent a version number.
- **Do not edit `gradle/wrapper/` by hand.** Run `./gradlew wrapper --gradle-version <version>` twice, so that every wrapper file is updated.
- **Keep a library's public API small.** Turn on `explicitApi()` in a new library, and do not add it to an app.

## Major — Write current Kotlin

- **Check the Kotlin version in the build first, then use the form that fits it.**

| Older code | Current code | Since |
|---|---|---|
| `kotlinOptions { }` | `kotlin { compilerOptions { } }` | an error since Kotlin 2.2 |
| `kapt` | KSP in a Gradle build, when the library supports it | |
| `_state` and `state` as a pair | one `val` with an explicit `field = ...`; keep the pair if it has a custom getter, is `open` or is delegated | Kotlin 2.4 |
| context receivers | context parameters | Kotlin 2.4; receivers stopped working in 2.3.20 |
| `Clock` and `Instant` from `kotlinx.datetime` | `kotlin.time.Clock` and `kotlin.time.Instant`; convert for a library that still uses the old type | Kotlin 2.3 |
| `enumValues<T>()`, `values()` | `enumEntries<T>()`, `entries` | Kotlin 2.0, 1.9 |
| plugin `io.gitlab.arturbosch.detekt` | `dev.detekt` | detekt 2, still alpha: do not move a project to it unasked |
| `com.pinterest.ktlint` | `io.github.ktlint.core` | ktlint 2 |
