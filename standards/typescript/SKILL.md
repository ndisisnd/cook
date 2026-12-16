---
name: typescript
description: TypeScript 7.x language standards (6.x API kept for tools) for type safety, narrowing, modules, and parsing untrusted data. Use for TypeScript implementation or review work; load refs only for tooling, testing, or validation-specific tasks.
metadata:
  targets: "TypeScript 7.0 (7.1 in RC; 6.x API kept for tools that import it) · typescript-eslint 8 · Node.js 26 LTS"
  last_reviewed: 2026-12-16
  triggers:
    files:
      - '**/*.ts'
      - '**/*.tsx'
      - 'tsconfig.json'
      - 'eslint.config.*'
      - 'jest.config.*'
      - 'vitest.config.*'
    keywords:
      - type
      - interface
      - generic
      - enum
      - union
      - readonly
      - async
      - import
      - export
      - validate
      - sanitize
      - auth
      - token
      - secret
      - eslint
      - jest
      - vitest
---

# TypeScript Standards

This shelf covers the TypeScript language. Runtime rules live in `nodejs`, and the security rules for untrusted input, secrets and injection live in `global`.

Target: TypeScript 7.0 for `tsc`. Every 6.0 deprecation is a hard error in 7.0; never use one. Tools that import the `typescript` package (typescript-eslint 8, ts-jest) still need the 6.x API: keep the alias in `refs/tooling.md`.

## Tools first

Run `tsc --noEmit` and `eslint . --max-warnings 0` with typescript-eslint `strictTypeChecked`, as configured in `stacks/web/tsconfig.json` and `stacks/web/eslint.config.js`, and fix everything they report before reading on. Until a project has that config, the rules below still apply as written. Setup: `refs/tooling.md`.

## Critical — Boundaries and unsafe code

- **Parse data from every I/O boundary as `unknown` with a schema, then use the parsed result; never cast it with `as`.** Use the project's validator (Zod 4 by default) at API and persistence boundaries for `req.body`, `req.query`, `JSON.parse`, decoded tokens and `process.env`. Zod details: `refs/security.md`.
- **Avoid `any`.** Prefer `unknown`, generics, or a narrowly scoped escape hatch with a comment when interop forces it.
- **Never use `eval`, the `Function` constructor, or string literals as timer callbacks.**

## Major — Type correctness

- **TypeScript 6.0 and 7.0 default `strict` to `true`. Keep it on; never set `"strict": false` in a new project.**
  A repo upgrading from 5.x without strict sets `"strict": false` explicitly, then enables the sub-flags one at a time.
- **Avoid the non-null assertion (`!`).** Use narrowing (`typeof`, `instanceof`, if-checks) instead.
- **Write only syntax that type stripping can erase:** no `enum`, no `namespace` with runtime code, no constructor parameter properties, no `import x = require()`. Node.js type stripping and `erasableSyntaxOnly` reject these.
- **Use literal unions or `as const` objects instead of `enum`.**
- **Use `never` in switch `default` to catch unhandled union members at compile time.**
- **`import type` for types.** With `verbatimModuleSyntax` on, a type-only import without `type` is a compile error.
- **No `require()` in TypeScript source — use `import`.**
- **Catch with `catch (e: unknown)` and narrow before use.** Avoid `.then().catch()` chains.
- **No `@ts-ignore` — use `@ts-expect-error`** (self-documents intent; fails if the error disappears).
- **Never use a global `eslint-disable`;** suppress per line with a reason, and fix the root cause.
- **Never use the `Function` type.** Use a typed signature: `() => void`.
- **No empty interfaces — use `type` or a non-empty interface.**
- **After editing `.ts` or `.tsx` files, check the editor, LSP or MCP diagnostics, then run the repo's typecheck (`tsc --noEmit` or equivalent), lint and test commands for the changed surface.** Use auto-fix only when the repo already expects it.
