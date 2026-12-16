---
last_reviewed: 2026-12-17
---

# Node.js Tooling

The Node kit (lint and type-check config), modules, Node 26 changes and the permission model. CI topology lives in `global/refs/cicd.md`.

## Major — The Node kit

Copy this as `eslint.config.js`, use the Node tsconfig from `typescript/refs/tooling.md`, and add the dev dependencies (pinned at the time of `last_reviewed`): `eslint@^10.17.0`, `@eslint/js@^10.0.1`, `typescript-eslint@^8.76.0`, `eslint-plugin-n@^18.6.0`, `globals@^17.15.0`, `@types/node@^26.6.12`, plus the TypeScript 7 alias from `typescript/refs/tooling.md`.

```js
import js from '@eslint/js';
import { defineConfig, globalIgnores } from 'eslint/config';
import n from 'eslint-plugin-n';
import globals from 'globals';
import tseslint from 'typescript-eslint';

export default defineConfig([
  globalIgnores(['dist', 'coverage']),
  js.configs.recommended,
  tseslint.configs.strictTypeChecked,
  n.configs['flat/recommended-module'],
  {
    languageOptions: {
      globals: globals.node,
      parserOptions: { projectService: true, tsconfigRootDir: import.meta.dirname },
    },
    rules: {
      // `void p` does not handle a rejection: attach .catch() or use a helper that does.
      '@typescript-eslint/no-floating-promises': ['error', { ignoreVoid: false }],
      '@typescript-eslint/switch-exhaustiveness-check': 'error',
      'no-eval': 'error',
      'n/no-sync': ['error', { allowAtRootLevel: true }],
      'n/no-process-exit': 'error',
      'n/prefer-node-protocol': 'error',
      // tsc owns these (noUnusedLocals, noFallthroughCasesInSwitch, module resolution).
      '@typescript-eslint/no-unused-vars': 'off',
      'no-fallthrough': 'off',
      'n/no-missing-import': 'off',
    },
  },
  { files: ['**/*.{js,mjs,cjs}'], extends: [tseslint.configs.disableTypeChecked] },
]);
```

- **Run `tsc --noEmit` then `eslint --max-warnings 0 .` in CI and before every commit.** The kit's proof lives in the cook repo at `kits/nodejs/` (`node kits/nodejs/check.mjs`).
- **Route deliberate fire-and-forget calls through one helper that attaches `.catch()`** (`fireAndForget(p, log)`), because the kit counts `void p` as unhandled.
- **The shutdown deadline is the one legitimate `process.exit()`;** mark it with `// eslint-disable-next-line n/no-process-exit -- shutdown deadline`. `n/no-sync` allows sync calls at module top level, so boot-time reads still pass.

## Major — Modules and runtime changes

- **Prefer ESM for new packages.** CommonJS can `require()` a synchronous ES module (stable since Node 25.4); a module with top-level `await` throws `ERR_REQUIRE_ASYNC_MODULE`. Do not mix `require` and `import` inside one ESM file; keep CJS interop at a clear boundary.
- **Node 26 removed `res.writeHeader()` (use `writeHead()`) and warns on `module.register()` (use `module.registerHooks()`).** Replace both when you touch the code.
- **The permission model limits mistakes by trusted code; it is not a sandbox for untrusted code.** Under `--permission`, file system, network (since Node 25), child processes, workers, native addons and WASI are denied unless granted with `--allow-fs-read`, `--allow-fs-write`, `--allow-net`, `--allow-child-process`, `--allow-worker`, `--allow-addons` or `--allow-wasi` (or the `permission` object in `node.config.json`). Start with `--permission-audit` (Node 25.8+), which logs violations without blocking them.
