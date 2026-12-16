---
name: nodejs
description: Node.js runtime standards for promise and error lifecycle, event loop safety, graceful shutdown, streams/backpressure, Buffer memory safety, runtime pinning, package installs, environment loading, and native TypeScript execution. Use for Node service, CLI, worker, or server runtime implementation and review; co-loads with TypeScript when code is TypeScript.
metadata:
  targets: "Node.js 26 LTS · Node 24 in maintenance (EOL 2028-04-30) · Node 20 is EOL"
  last_reviewed: 2026-12-16
  triggers:
    files:
      - 'server.{ts,js,mjs,cjs}'
      - 'app.{ts,js,mjs,cjs}'
      - '**/*.server.{ts,js,mjs,cjs}'
      - '**/*.cjs'
      - '**/server/**'
      - '.nvmrc'
      - '.node-version'
    keywords:
      - node
      - express
      - fastify
      - nestjs
      - hono
      - elysia
      - node:http
      - process
      - event loop
      - stream
      - backpressure
      - worker_threads
      - graceful shutdown
      - npm ci
      - unhandledRejection
      - Buffer
      - AbortController
      - dotenv
---

# Node.js Standards

This shelf covers Node.js runtime failure modes only. TypeScript rules live in `typescript`; security, API, auth and CI rules in `global`; persistence in `database`.

Target: Node.js 26 LTS (Active LTS since 2026-10-28). Node 24 is in maintenance LTS until 2028-04-30: keep existing services on it only with a plan to move. Node 20 reached end of life on 2026-04-30.

## Critical — Promises, errors and the process

- **Every promise is awaited, returned, or has an explicit rejection handler; no floating promises.** Node exits on unhandled rejections by default, and unobserved rejections still make failures nondeterministic. `void` is allowed only for a documented fire-and-forget call that attaches `.catch()` or routes through a helper that centralizes rejection logging.
  Example helper: `fireAndForget(p) { p.catch((e) => logger.error(e)) }`.
- **Catch throws across callback, timer, and event boundaries locally** and turn them into rejections or `'error'` events, because a throw in `setTimeout`, an `EventEmitter` or a stream callback escapes the original `.catch()`. Always register an `'error'` listener on an emitter or stream that can emit one: an unhandled `'error'` event crashes the process.
- **Global `unhandledRejection` / `uncaughtException` handlers are last-resort logging plus graceful exit**, never primary control flow, and never resume normal operation after `uncaughtException`. Keep business logic out of process-level exception handlers: prefer one local error boundary per unit of work.
- **Never call `process.exit()` inside a request handler or library code.** Throw or return an error, or trip readiness and let the supervisor restart the process.

## Major — Runtime safety

- **Never block the event loop on the request path.** No synchronous CPU work such as large `JSON.parse`, `crypto.pbkdf2Sync`, compression or image transforms, and no sync fs such as `readFileSync` or `existsSync` in a hot handler; move CPU-heavy work to `worker_threads`, a job queue, or another process (keep worker message payloads small), and use async APIs for I/O.
- **Handle `SIGTERM` and `SIGINT` for graceful shutdown:** fail readiness or stop accepting connections, drain in-flight work, close DB, Redis and pool resources, then exit, all under a hard deadline shorter than the orchestrator's kill timeout. Pattern: `refs/runtime-safety.md`.
- **Bound every outbound I/O call with a timeout or cancellation.** Use `AbortSignal.timeout()` for `fetch` and compatible SDKs and driver-level query, statement or acquisition timeouts elsewhere, and propagate cancellation downstream when the client disconnects or the deadline expires.
- **Respect stream backpressure.** Prefer `stream/promises.pipeline()` for multi-stream flows so errors and cleanup propagate; if using `.pipe()`, attach error handling and teardown for every stream in the chain. Check the return value of `writable.write()`: when it returns `false`, pause production and resume on `'drain'`.
- **Use `Buffer.alloc` for buffers that may be read before full overwrite.** Use `Buffer.allocUnsafe` only when every byte is overwritten before any read, response, log, or serialization, because unsafe buffers can leak prior heap contents, and never reuse a buffer across requests or tenants unless it is fully overwritten.

## Major — Supply chain and configuration

- **Run a maintained LTS Node line in production, and pin the runtime and package manager** (`engines.node`, `.nvmrc` or `.node-version`, the Docker base image, CI setup, plus `packageManager`). Corepack is not bundled from Node 25 on: install it explicitly (`npm install -g corepack`) or use the package manager's own version pinning.
- **Use frozen lockfile installs in CI and production:** `npm ci`, `pnpm install --frozen-lockfile`, or `yarn install --immutable`, never a mutable install.
- **Secrets load from the environment or a secret manager, validated at boot, and fail fast**, before accepting traffic or running jobs. Load env files with `node --env-file=.env` (`--env-file-if-exists` when optional) or `process.loadEnvFile()`, with no `dotenv`, validate with a schema (Zod 4: `z.object({ DATABASE_URL: z.url() }).parse(process.env)`), and never fall back to a default value for a production secret. `.env` is for local development only; never commit it.
- **Native TypeScript:** Node 26 (and Node 24.12+) runs `.ts` directly through type stripping, on by default. It only erases types: no type check, no `tsconfig.json`, no `enum`, runtime `namespace`, or parameter properties. Use `node file.ts` for dev and scripts, and `tsx` only for `paths` aliases or non-erasable syntax in legacy code. Keep `tsc --noEmit` in CI and set `erasableSyntaxOnly`. `--experimental-transform-types` is removed in Node 26.
- Modules, Node 26 changes, the permission model and lint rules for Node: `refs/tooling.md`.
