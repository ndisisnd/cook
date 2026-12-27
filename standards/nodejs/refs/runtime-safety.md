---
last_reviewed: 2026-12-27
---

# Node.js Servers and Containers

Shutdown, HTTP server hardening, and Docker for long-lived Node services. The runtime rules themselves are in `SKILL.md`.

## Critical — Graceful shutdown

- **Trap `SIGTERM` and `SIGINT` for long-lived services: stop accepting new work, fail readiness, drain in-flight work, close pools and listeners, then exit.** Always set a hard deadline shorter than the orchestrator's kill timeout, so shutdown can never wait forever on in-flight requests or a database close:

```js
async function shutdown() {
  readiness.fail();
  setTimeout(() => process.exit(1), 25_000).unref();
  server.close(async () => {
    await Promise.allSettled([db.end(), redis.quit()]);
    process.exit(0);
  });
}
process.once('SIGTERM', shutdown);
process.once('SIGINT', shutdown);
```

## Major — HTTP server hardening

- **Set an explicit body-size limit on every body parser** (`express.json({ limit: '100kb' })`), sized to the largest legitimate payload. Hono has no default limit: add `bodyLimit()`.
- **Collapse or reject duplicate query and body parameters in the schema**, because handlers that read `req.query.x` as a string break on `?x=1&x=2`. `hpp()` has no effect on the query string in Express 5.

## Major — Docker images

- **Run `CMD ["node", ...]` directly under an init (`docker run --init`, `tini`, or `dumb-init`).** Node as PID 1 applies no default signal actions and does not reap zombies, and `CMD npm start` does not forward signals, so the shutdown handler never fires.
- **Run as `USER node` with `COPY --chown=node:node`,** list `node_modules`, `.git` and `.npmrc` in `.dockerignore`, and install with `npm ci --omit=dev` in a multi-stage build.
