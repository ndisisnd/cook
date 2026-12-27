<!-- Hand-maintained routing index. Keep in sync with SKILL.md frontmatter. -->
# nodejs Skills Index

## File Match (auto-check against the file you are editing)

| Skill | File pattern | Keywords |
| ----- | ------------ | -------- |
| **nodejs** | `server.{ts,js,mjs,cjs}`, `app.{ts,js,mjs,cjs}`, `**/*.server.{ts,js,mjs,cjs}`, `**/*.cjs`, `**/server/**`, `.nvmrc`, `.node-version` | nodejs, expressjs, express.js, fastify, nestjs, hono, elysia, node:http, process, event loop, readable stream, backpressure, worker_threads, graceful shutdown, npm ci, unhandledRejection, Buffer.from, dotenv, node:fs, --env-file, permission model, require(esm), pino, winston |
| nodejs → runtime-safety ref | `server.{ts,js,mjs,cjs}`, `app.{ts,js,mjs,cjs}`, `**/server/**`, `Dockerfile`, `**/Dockerfile` | graceful shutdown, SIGTERM, SIGINT, express app, express server, express middleware, expressjs, express.js, fastify, hono |
| nodejs → api ref | `content:'express'`, `content:"express"`, `content:'fastify'`, `content:"fastify"`, `content:'hono`, `content:"hono`, `content:'@hono/`, `content:"@hono/`, `content:'@nestjs/`, `content:"@nestjs/`, `content:'@trpc/`, `content:"@trpc/` | express app, express server, express route, express router, express middleware, express api, expressjs, express.js, in express, using express, with express, express with typescript, express handler, express backend, express 5, fastify, hono, nestjs, trpc |
| nodejs → tooling ref | `package.json`, `.nvmrc`, `.node-version`, `.npmrc`, `.env.example` | npm ci, lockfile, --env-file, permission model, require(esm) |

> Load `<SKILLS>/nodejs/SKILL.md` for Node runtime work.
> Load `<SKILLS>/nodejs/refs/runtime-safety.md` for a long-lived server: shutdown, body limits, duplicate parameters, or Docker images.
> Load `<SKILLS>/nodejs/refs/api.md` for Express, Fastify, Hono, NestJS or tRPC, or for sharing API types with a client. It also loads without this shelf when a touched file imports one of them (`LONE_REFS` in `cook_route.py`).
> Load `<SKILLS>/nodejs/refs/tooling.md` for modules, Node 26 changes, the permission model, or Node lint rules.
