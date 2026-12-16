---
last_reviewed: 2026-12-17
---

# Tooling And Upgrades

The Next kit (lint config and build gate), Node, Docker, bundling and the upgrade protocol.

## Major — The Next kit

Copy this as `eslint.config.mjs`. On a web-stack project, spread the stack config (`stacks/web/eslint.config.js`) first and drop `nextTs`, since the stack already runs `strictTypeChecked`; then run `next typegen` before ESLint, or type-aware rules report every `PageProps` use as an error type.

```js
import { defineConfig, globalIgnores } from 'eslint/config';
import nextVitals from 'eslint-config-next/core-web-vitals';
import nextTs from 'eslint-config-next/typescript';

export default defineConfig([
  ...nextVitals,
  ...nextTs,
  globalIgnores(['.next/**', 'next-env.d.ts']),
]);
```

Add to `package.json` (versions at the time of `last_reviewed`): `next@^16.5.2`, `eslint@^10.17.0`, `eslint-config-next@^16.5.2`, the TypeScript alias `"typescript": "npm:@typescript/typescript6@^6.0.2"` (its `typescript` peer stops below 6.1), and these overrides:

```json
"overrides": {
  "eslint-plugin-react": { "eslint": "$eslint" },
  "eslint-plugin-jsx-a11y": { "eslint": "$eslint" },
  "eslint-plugin-import": { "eslint": "$eslint" }
}
```

- **Run `eslint --max-warnings 0 .` and `next build` as separate CI gates.** `next lint` and the `eslint` key in `next.config` are removed in 16, and `next build` no longer lints (codemod: `npx @next/codemod@canary next-lint-to-eslint-cli .`). The kit's proof lives in the cook repo at `kits/nextjs/` (`node kits/nextjs/check.mjs`).
- **`eslint-config-next` 16.5 runs on ESLint 10, but its bundled `eslint-plugin-react`, `eslint-plugin-jsx-a11y` and `eslint-plugin-import` still declare ESLint 9 peers**, so install with the overrides above, not `--legacy-peer-deps`.

## Major — build, runtime and Docker

- **Turbopack is the default bundler for `next dev` and `next build` in 16; do not add `--turbo` or `--turbopack` flags.** Turbopack options live under the top-level `turbopack` key, not `experimental.turbo`.
- **Opt out with `--webpack` only when a custom `webpack` config or plugin cannot move to Turbopack.** `next build` fails if a `webpack` config exists and you did not choose.
- **Next.js requires Node.js 20.9+ (end-of-life) and TypeScript 5.1+.** Run Node.js 26 LTS in CI, Docker, and production; Node 24 is in maintenance. Never use Node 18 or 20 base images.
- **Docker: set `output: 'standalone'` and use a `node:26-alpine` base image.** Run `node server.js` from `.next/standalone` with `.next/static` and `public` copied in.
- **`serverExternalPackages: ['pkg']` keeps native or non-bundleable packages (for example `bcrypt`) out of the server bundle.** `transpilePackages: ['pkg']` compiles untranspiled ESM or TypeScript packages, and `experimental.optimizePackageImports` trims barrel imports for icon and utility libraries.
- **`serverRuntimeConfig` and `publicRuntimeConfig` are removed; use env vars.**
- **`next build` no longer prints `First Load JS` sizes.** Measure with `next analyze` (`--output` writes to `.next/diagnostics/analyze`; `next build --analyze` since 16.5) and Core Web Vitals.
- **The Next.js 16 dev server exposes an MCP endpoint at `/_next/mcp`** (on by default). Connect agents through the `next-devtools-mcp` package; disable it with `experimental.mcpServer: false`.

## Major — upgrade protocol

1. Check the installed versions against the patch floor in `SKILL.md` first.
2. Run `npx next upgrade` (Next.js 16.1+) or `npx @next/codemod@canary upgrade latest` from older versions. Run the official codemods before any manual fix.
3. The upgrade codemod migrates `turbopack` config, `next lint` to the ESLint CLI, `middleware` to `proxy`, and `unstable_` prefixes. Run `npx @next/codemod@canary next-async-request-api .` separately if sync request APIs remain.
4. Review breaking changes the codemod does not fix: the `revalidateTag` second argument, parallel route `default.tsx`, `next/image` defaults, and the removed AMP and runtime config.
5. Run `next dev`, `next build`, lint, and tests after each step; report codemod failures and manual fixes.
