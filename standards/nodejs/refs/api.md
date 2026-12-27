---
last_reviewed: 2026-12-27
---

# TypeScript and Node.js API Frameworks

Express, Fastify, Hono, NestJS and tRPC, and sharing types with clients. Read the shared rules and the part for the project's framework; never switch framework unasked. HTTP contracts are in `global/refs/api-design.md`, webhooks and retries in `global/refs/integrations.md`. Checked against Express 5.3, Fastify 5.12, Hono 5 (4 where noted), NestJS 12 and tRPC 11.

## Major — Every framework

- **Give every route one input schema, derive the type from it, and use only the parsed result.** Decide what happens to unknown fields: `z.object` drops them, `z.strictObject` rejects them, and plain JSON Schema keeps them unless `additionalProperties` is `false`.
- **Declare the response shape separately from the input and the database row**, so a new private column does not reach clients by default.
- **Use one shared error handler** that logs the full error, sends known errors with their status, and sends a generic 500 for the rest.
- **Set the signed-in user only in the auth step, in the framework's typed request context.**
- **Export the app without starting it, and test through it:** `app.inject()` in Fastify, `app.request()` in Hono, supertest in Express and NestJS.

## Major — Express

- **Know what version 5 catches: a rejected promise the handler returns or awaits.** Pass callback and timer errors to `next(err)` yourself. Version 4 catches no async error.
- **Register error middleware last, with all four arguments `(err, req, res, next)`.** If `res.headersSent` is true, return `next(err)`.
- **Register webhook routes before `express.json()`, with `express.raw({ type: 'application/json' })` on the route**, because the JSON parser discards the original bytes.
- **Set `trust proxy` to your proxy's addresses, never `true`**, or a client can invent its IP address and avoid rate limits.
- **Never write to `req.query` in version 5.** It is parsed again on each read, so changes are lost; keep the parsed query in `res.locals`. `req.body` is `undefined` when nothing was parsed.

## Major — Fastify

- **Declare a response schema for every status code you send, using `2xx` or `default` for the rest.** Undeclared fields are dropped only where a schema matches, and only from objects: a string from `JSON.stringify` is sent whole.
- **Set an error handler with `setErrorHandler`.** The default sends every error's message to the client, database errors included, in production too.
- **Add an auth hook in the plugin that holds the routes, or wrap it in `fastify-plugin`**; a hook inside a plain plugin does not protect routes outside it. In an async hook, `return reply.code(401).send(…)`: without the `return`, a reply sent later lets the protected handler run.
- **Set `trustProxy` to an IP or CIDR, never a number.** Since 5.12.1 a number trusts nothing, so all clients share the proxy's address.
- **For a webhook, keep the raw body** with a parser scoped to that plugin: `addContentTypeParser('application/json', { parseAs: 'buffer' }, …)`.

## Major — Hono

- **Validate with `zValidator` or `sValidator` and read `c.req.valid('json')`, not `c.req.json()`.** A request without a JSON content type reaches the schema as `{}`, so an all-optional schema accepts it.
- **In `onError`, return `err.getResponse()` for an `HTTPException` first**, or every 400 and 401 becomes a 500.
- **Register middleware before the routes it protects**, because Hono runs them in the order they were added. Add `bodyLimit()`: Hono has no limit of its own.
- **Chain routes and `.route()` calls when you export the app type for the typed client**, and return `c.json(body, status)` with an explicit status.
- **For a webhook, read `await c.req.text()` and verify that string before parsing it.**

## Major — NestJS

- **Register one global pipe: `new ValidationPipe({ whitelist: true, forbidNonWhitelisted: true, transform: true })`.** The defaults neither strip nor reject unknown fields.
- **Type every `@Body()`, `@Query()` and `@Param()` object with a DTO class imported as a value.** The pipe silently skips interfaces, type aliases and unions, and `import type` drops the class's rules. Check arrays with `ParseArrayPipe({ items: Dto })`, and nested objects with `@ValidateNested()` plus `@Type(() => Dto)`.
- **Build with `tsc` or the Nest CLI, never esbuild, `tsx` or `node file.ts`.** Nest needs decorator metadata: esbuild drops it, which turns validation off without an error. cook's erasable-syntax and `import type` rules do not apply to Nest classes.
- **Enforce access in guards, never in path-bound middleware**, which routing differences have let requests skip. Register the login guard with `APP_GUARD`, and opt public routes out explicitly.
- **Never store request data on a service.** Providers are singletons shared by all callers: pass the user as an argument or use `AsyncLocalStorage`.
- **For a webhook, create the app with `{ rawBody: true }` and read `req.rawBody`.**

## Major — tRPC

- **Give every procedure that takes data an `.input()` schema.** Without one the input is `undefined` and nothing is checked.
- **Build private procedures on one `protectedProcedure`** that throws `UNAUTHORIZED` and passes the user on with `opts.next({ ctx })`. Check ownership after `.input()`; middleware placed before it sees no input.
- **Add `.output()` where the record holds private fields.** Undeclared keys are stripped; a mismatch returns a 500.
- **Replace the message of `INTERNAL_SERVER_ERROR` in `errorFormatter`, and log the original in `onError`.** Unexpected errors otherwise send their own message, such as database text, even in production. Stack traces are sent unless `NODE_ENV` is `production`.
- **Set `maxBatchSize` and `maxBodySize`, and count rate limits per procedure call**, because one batched request can hold many calls.
- **With cookie login, check `Origin` on mutations.** tRPC accepts `multipart/form-data`, which another site can send without a preflight.
- **In React, use `@trpc/tanstack-react-query`**; `@trpc/react-query` is deprecated.

## Major — Sharing types with clients

- **Use tRPC or Hono's typed client when one team ships both sides in TypeScript; use OpenAPI with a generated client when other teams, languages or mobile apps call the API.**
- **Import the server's type with a whole-statement `import type { AppRouter }`, never `import { type AppRouter }`**, which still loads the server module in the client under `verbatimModuleSyntax`.
- **Keep runtime checks, and keep changes compatible with the previous client.** Types disappear at build time, and open tabs and installed apps keep calling the new server.
