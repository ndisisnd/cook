---
name: typescript
description: TypeScript 7.x language standards (6.x API kept for tools) for type safety, narrowing, modules, and parsing untrusted data. Use for TypeScript implementation or review work; load refs only for tooling, testing, or validation-specific tasks.
metadata:
  targets: "TypeScript 7.0 (7.1 in RC; 6.x API kept for tools that import it) · typescript-eslint 8 · Node.js 26 LTS"
  last_reviewed: 2026-12-17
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

Run `tsc --noEmit` and `eslint --max-warnings 0 .` with a kit config: `stacks/web` for web apps, the Node kit (`nodejs/refs/tooling.md`) for Node services and CLIs. Fix everything they report before reading on. Together they reject `any`, the `Function` type, non-null assertions, `@ts-ignore`, `require()`, empty interfaces, `eval` and string code, non-exhaustive switches, non-erasable syntax such as `enum`, type imports without `type`, and untyped `catch` variables; the rules below are what they cannot check. Setup: `refs/tooling.md`.

## Critical — Boundaries and unsafe code

- **Parse data from every I/O boundary as `unknown` with a schema, then use the parsed result; never cast it with `as`.** Use the project's validator (Zod 4 by default) at API and persistence boundaries for `req.body`, `req.query`, `JSON.parse`, decoded tokens and `process.env`. Zod details: `refs/security.md`.

## Major — Type correctness

- **TypeScript 6.0 and 7.0 default `strict` to `true`. Keep it on; never set `"strict": false` in a new project.**
  A repo upgrading from 5.x without strict sets `"strict": false` explicitly, then enables the sub-flags one at a time.
- **Use literal unions or `as const` objects instead of `enum`.**
- **Write only syntax that type stripping can erase:** no runtime `namespace`, no constructor parameter properties, no `import x = require()`. `erasableSyntaxOnly` enforces it where the kit runs. NestJS is the exception: see `nodejs/refs/api.md`.
- **Never use a global `eslint-disable`;** suppress per line with a reason, and fix the root cause.
- **After editing `.ts` or `.tsx` files, check the editor, LSP or MCP diagnostics, then run the repo's typecheck (`tsc --noEmit` or equivalent), lint and test commands for the changed surface.** Use auto-fix only when the repo already expects it.
