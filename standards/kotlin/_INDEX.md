<!-- Hand-maintained routing index. Keep in sync with SKILL.md frontmatter. -->
# kotlin Skills Index

## File Match (auto-check against the file you are editing)

| Skill | File pattern | Keywords |
| ----- | ------------ | -------- |
| **kotlin** | `**/*.kt` | kotlin, kotlinx, ktor, ktlint, ktfmt, detekt, stateflow, sharedflow, runblocking |
| kotlin → coroutines ref | `content:suspend`, `content:kotlinx.coroutines` | coroutine, coroutines, suspend, flow, stateflow, sharedflow, runblocking, dispatcher |
| kotlin → testing ref | `**/src/test/**/*.kt`, `**/src/*Test/**/*.kt`, `**/*Test.kt`, `content:runTest`, `content:kotlin.test` | test, tests, runtest, mockk, kotest, turbine |
| kotlin → backend ref | `content:io.ktor`, `content:org.springframework` | ktor, spring, spring boot, jpa |

> Load `<SKILLS>/kotlin/SKILL.md` for any `.kt` file. `cook_route.is_kotlin_file` also loads it for a Gradle build file, a version catalog or a `.kts` script that names Kotlin, so a Java-only build stays out.
> Load `<SKILLS>/kotlin/refs/coroutines.md` for suspend code and Flow, `<SKILLS>/kotlin/refs/testing.md` for tests, and `<SKILLS>/kotlin/refs/backend.md` for Spring or Ktor.
> Never add coroutine, flow, launch, scope, sealed, compose, gradle or spring as vocabulary aliases: other languages, Docker and everyday sentences use them.
