---
name: cloudflare
description: Cloudflare Workers platform standards. Use when writing or reviewing a Worker, its Wrangler or cf configuration, or code that uses KV, D1, R2, Queues or Durable Objects — tool choice, secrets, request isolation, background work, data store guarantees, compatibility dates and tests.
metadata:
  targets: "Wrangler 4 · Cloudflare CLI (cf) 1.x · @cloudflare/vitest-plugin 1.x"
  last_reviewed: 2026-12-23
  triggers:
    files:
      - '**/wrangler.toml'
      - '**/wrangler.json'
      - '**/wrangler.jsonc'
      - '**/wrangler.config.ts'
      - '**/cloudflare.config.ts'
    keywords:
      - cloudflare workers
      - cloudflare worker
      - wrangler
      - cloudflare.config.ts
      - durable object
      - durable objects
      - workers kv
      - cloudflare kv
      - cloudflare d1
      - cloudflare r2
      - cloudflare queues
---

# Cloudflare

This shelf covers Workers, KV, D1, R2, Queues and Durable Objects. It does not cover DNS, WAF or Zero Trust. General SQLite rules live in `database/refs/sqlite.md`.

## Critical — Tool choice

- **Keep the CLI the project already uses.** A `cloudflare.config.ts` file means the project uses `cf`. A `wrangler.toml`, `wrangler.json` or `wrangler.jsonc` file without it means the project uses Wrangler. A `wrangler.config.ts` file beside `cloudflare.config.ts` only holds bundler settings for a `cf` project. Neither tool reads the other's project configuration. Use `cf` for a new project. Do not run `cf migrate` unless the user asks for it.
- **Check whether a data command reaches production before you run it.** `cf` resource commands act on remote data by default, while some Wrangler commands default to local data. To test a D1 migration locally, run `wrangler d1 migrations apply <DATABASE_NAME> --local` or `cf d1 migrations apply <DATABASE_ID> --local`; `cf` accepts only the database ID, not its name.

## Critical — Secrets and request isolation

- **Never put a secret in a plain variable** (`vars` in Wrangler, `bindings.text()` or `bindings.json()` in `cf`). Set it with `wrangler secret put <NAME>` or `cf workers secrets update <NAME> --worker <WORKER_NAME>`, and declare its name in `secrets.required` (Wrangler) or with `bindings.secret()` (`cf`).
- **Never give a plain variable the same name as an existing secret.** The deployment succeeds, replaces the secret with the variable and deletes the secret.
- **Keep local secrets in either `.dev.vars` or `.env`, not both**, because Wrangler ignores `.env` when `.dev.vars` exists. Add `.dev.vars*` to `.gitignore` as well as `.env*`.
- **Never store request data in a module-level variable.** One isolate serves many requests, so one user's data can reach another user. Pass the data through function arguments.

## Critical — Data stores and queues

- **Use `db.batch()` when several D1 writes must succeed or fail together.** D1 rejects `BEGIN` and `COMMIT`. When a write depends on a check, put both in one `UPDATE … WHERE … RETURNING` statement, because a separate `SELECT` lets two requests pass the same check.
- **Save the child rows before a D1 migration rebuilds their parent table.** D1 keeps foreign keys on, and `PRAGMA defer_foreign_keys=on` does not stop `ON DELETE CASCADE` when the parent table is dropped. Read `database/refs/sqlite.md` before you write or apply such a migration.
- **Never use KV for a counter, a lock or any read-then-write.** A change can take 60 seconds or more to appear in other locations, and a "key not found" result is cached too. Use a Durable Object instead.
- **Make every queue consumer idempotent, because a message can arrive more than once.** Deduplicate on a unique ID that the producer puts in the message. Call `ack()` on each message after its work succeeds; otherwise one failure retries the whole batch.
- **Configure a dead-letter queue for every consumer** (`dead_letter_queue` in Wrangler, `deadLetterQueue` in `triggers.queue()` in `cf`). Without one, a message is permanently deleted when its retries run out.

## Critical — Durable Objects

- **Create one Durable Object for each thing that needs coordination**, such as a room, a document or a tenant. Never route all traffic through one global object, because each object handles requests on a single thread.
- **Write important state to the object's storage, not only to class properties.** Memory is lost when the object is evicted or crashes.
- **Check state again after awaiting `fetch()` or other external I/O.** Other requests can run during that wait and change the state.
- **Declare each new class in `exports` with SQLite storage when the Worker has no `migrations` history.** If it has that history, add the class to `new_sqlite_classes` in a new migration instead. The first form below is for Wrangler. The second is for `cf`: it goes under `worker`, with `exports` imported from `cf/config`.

```jsonc
"exports": { "ChatRoom": { "type": "durable-object", "storage": "sqlite" } }
```

```ts
exports: { ChatRoom: exports.durableObject({ storage: "sqlite" }) }
```

- **Do not switch a Wrangler project from `migrations` to `exports` as a side effect.** A Worker can use only one of them, and it cannot return to `migrations` after it deploys with `exports`. When the user asks for the switch, declare every live class and match its existing storage (`sqlite` or `legacy-kv`).
- **Never set a class to `state: "deleted"` without the user's confirmation.** The deployment permanently deletes all of the class's stored data. To rename a class, use `state: "renamed"` with `renamed_to` (`renamedTo` in `cf`).

## Major — Runtime

- **Await or return every promise, or pass it to `ctx.waitUntil()`.** The runtime can cancel any other promise. Use `waitUntil()` only for short work that the response does not need: in an HTTP request, all calls share 30 seconds after the response is sent. Send longer work, or work that must not be lost, to a Queue or a Workflow.
- **Call `ctx.waitUntil()` as a method; never destructure `ctx`.** A destructured `waitUntil` throws "Illegal invocation".
- **Stream large request and response bodies.** A Worker has 128 MB of memory, so `await response.text()` or `arrayBuffer()` on a large body can crash it.
- **Reach KV, D1, R2 and Queues through bindings inside a Worker, not through Cloudflare's REST API.**

## Major — Configuration and tests

- **Set the compatibility date to today in a new project, and never change it as a side effect in an existing one.** The key is `compatibility_date` in Wrangler and `compatibilityDate` in `cf`. Before you raise it, read the compatibility flags that take effect between the two dates, then test the Worker.
- **Add the `nodejs_compat` flag only when the compatibility date needs it.** Node.js compatibility is on by default from 2026-08-04, so omit the flag from new configuration. For dates from 2024-09-23 through 2026-08-03, add it when the code or a package needs Node.js APIs.
- **Generate the `Env` type instead of writing it by hand.** Run `wrangler types` after every configuration change. In a `cf` project, the Cloudflare Vite plugin writes the types during development and builds; outside Vite, run `cf workers types`.
- **Repeat every binding and variable in each Wrangler `env` block**, because environments do not inherit them. In `cf`, return a complete configuration for each mode.
- **Run Worker tests in the Workers runtime with `@cloudflare/vitest-plugin`.** It replaces `@cloudflare/vitest-pool-workers`. In `cloudflareTest()`, set `wrangler: { configPath }` for Wrangler or `config: true` for `cf`.
- **Put a new site on Workers static assets, not on Pages.** Do not migrate an existing Pages project unasked.
