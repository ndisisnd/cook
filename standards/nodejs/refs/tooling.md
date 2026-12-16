---
last_reviewed: 2026-12-16
---

# Node.js Tooling

Modules, Node 26 changes, the permission model, and the lint rules a Node project should enable. CI topology lives in `global/refs/cicd.md`.

## Tools first

Until a Node stack config ships, lint Node code with typescript-eslint `no-floating-promises` and `no-misused-promises` (or Oxlint `--type-aware`, stable since July 2026), plus eslint-plugin-n `n/no-sync`, `n/no-process-exit` and `n/prefer-node-protocol`. Use the `node:` prefix for core modules and global `fetch` before adding an HTTP client.

## Major — Modules and runtime changes

- **Prefer ESM for new packages.** CommonJS can `require()` a synchronous ES module (stable since Node 25.4); a module with top-level `await` throws `ERR_REQUIRE_ASYNC_MODULE`. Do not mix `require` and `import` inside one ESM file; keep CJS interop at a clear boundary.
- **Node 26 removed `res.writeHeader()` (use `writeHead()`) and warns on `module.register()` (use `module.registerHooks()`).** Replace both when you touch the code.
- **The permission model limits mistakes by trusted code; it is not a sandbox for untrusted code.** Under `--permission`, file system, network (since Node 25), child processes, workers, native addons and WASI are denied unless granted with `--allow-fs-read`, `--allow-fs-write`, `--allow-net`, `--allow-child-process`, `--allow-worker`, `--allow-addons` or `--allow-wasi` (or the `permission` object in `node.config.json`). Start with `--permission-audit` (Node 25.8+), which logs violations without blocking them.
