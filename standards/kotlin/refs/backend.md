---
last_reviewed: 2026-12-27
---
# Kotlin on the server

Read this for Spring or Ktor. Status codes, pagination and webhooks are in the global API rules.

## Critical — Spring

- **Apply the `kotlin("plugin.spring")` plugin, and `kotlin("plugin.jpa")` with JPA.** Kotlin classes are final, so without the first one `@Transactional` and other proxies fail. The second one adds the empty constructor that JPA needs, and from Kotlin 2.3.20 it also makes entities open. On older versions, add the JPA annotations to `allOpen`.
- **Do not make a JPA entity a data class.** Its `equals`, `hashCode` and `toString` read every constructor property, which breaks sets and can load lazy relations.
- **Put validation annotations where Spring reads them:** `@field:NotBlank` on a constructor property works in every version. A plain `@NotBlank` reaches the field only from Kotlin 2.4, or on 2.2 and 2.3 with the compiler option `-Xannotation-default-target=param-property`.
- **Never put `@Transactional` on a `suspend` function when the transaction manager is a blocking one, such as JPA or JDBC.** The transaction can commit before the body runs, with no error. Keep it on a normal function, and call that from `withContext(ioDispatcher)`. With a reactive manager, `@Transactional` and `TransactionalOperator` both work.
- **Do not expect `ThreadLocal` data to follow a coroutine to another thread.** Carry log fields with `MDCContext()`, and pass the user as an argument.
- **Bind request bodies to a class made for that request, never to an entity.** Make a required field nullable with `@field:NotNull`, so a missing value gives a validation error and not a parsing failure. Give an optional field a default, such as `= null`: nullable alone fails in kotlinx.serialization.

## Critical — Ktor

- **Install `HttpTimeout` with values on every client, and share one client for the whole application.** Without `requestTimeoutMillis`, `connectTimeoutMillis` and `socketTimeoutMillis` it sets no limit. Allow more time for long downloads, and close the client at shutdown.
- **Never block in a handler.** Move JDBC and file work to `withContext(ioDispatcher)`.
- **Never combine `anyHost()` with `allowCredentials = true` in CORS.** List the hosts.
- **Validate bodies with the `RequestValidation` plugin and a `validate<T>` block for each type, and map errors in `StatusPages`.** It does not check path or query values, so check those in the handler. Never send an exception's message to the client.
- **Put protected routes inside `authenticate { }`, and check in the handler that the caller owns the record.**

## Major — Shutdown

- **Tie background work to the application's own scope, and stop it with the server.** Launch from `Application` in Ktor, and from a bean that cancels its scope on destroy in Spring.
