---
last_reviewed: 2026-12-16
---

# TypeScript Tooling

Copy-ready setup for `tsc`, ESLint and Vitest. The web stack ships the same settings as files: `stacks/web/tsconfig.json` and `stacks/web/eslint.config.js`.

## Major — tsconfig

- **Node.js service or CLI (emitted by `tsc`):** `"module": "nodenext"`, `"types": ["node"]`, `"rootDir": "./src"`, `"outDir": "./dist"`, plus `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`, `noImplicitReturns`, `noImplicitOverride`, `noFallthroughCasesInSwitch`, `noUnusedLocals`, `noUnusedParameters`, `verbatimModuleSyntax`, `isolatedModules`, `erasableSyntaxOnly`, `rewriteRelativeImportExtensions` and `skipLibCheck`. `strict` omits these, so add them explicitly. Set no `target` or `lib`: the default tracks the latest ECMAScript, which Node 26 supports.
- Bundled app (Vite, Next.js, esbuild): `"module": "preserve"` (implies bundler resolution), `"noEmit": true`, `"allowImportingTsExtensions": true`, `"types"` for the target runtime (e.g. `["vite/client"]`). Keep the strictness flags. This matches `stacks/web`; an existing `module: esnext` + `moduleResolution: bundler` config also works, so change it only on its own.
- **Use `nodenext` for code Node.js loads directly and `preserve` for bundled code.** `moduleResolution: node10` is deprecated; `classic` is removed in 6.0.
- **Without `"types": ["node"]`, `process`, `Buffer`, and `node:` imports error**, because `types` defaults to `[]` since TypeScript 6.0. Do not add `"vitest/globals"`: tests import their APIs from `vitest`.
- **Without `"rootDir": "./src"`, output lands in `dist/src/`**, because since TypeScript 6.0 `rootDir` defaults to the folder that holds `tsconfig.json`.
- **Relative imports carry the real extension:** write `./user.ts`, and `rewriteRelativeImportExtensions` emits `./user.js`. For `noEmit` projects use `allowImportingTsExtensions`.
- **Delete options removed or deprecated in 6.0** (hard errors in 7.0): `baseUrl`, `outFile`, `target: es5`, `downlevelIteration`, `module: amd|umd|system|none`, `esModuleInterop: false`. Do not hide them with `ignoreDeprecations`.

## Major — TypeScript 7 alias

TypeScript 7.0 (the native compiler, 7.0.2 at the time of `last_reviewed`) has no programmatic API; 7.1 adds one but is still a release candidate. typescript-eslint 8 (peer range `typescript <6.1`), `ts-jest`, and other tools that import `typescript` still need 6.x. Pin 7 with `~`, not `^`, so 7.1 does not install untested, and check that `npx tsc --version` reports 7.x:

```json
"@typescript/native": "npm:typescript@~7.0.2",
"typescript": "npm:@typescript/typescript6@^6.0.2"
```

## Major — ESLint

Flat config only (`eslint.config.*`), composed with `defineConfig(js.configs.recommended, tseslint.configs.strictTypeChecked, {...})` from `eslint/config`:

- `languageOptions.parserOptions: { projectService: true, tsconfigRootDir: import.meta.dirname }`.
- Add `@typescript-eslint/switch-exhaustiveness-check: 'error'` (in no preset).
- Turn `@typescript-eslint/no-unused-vars` and `no-fallthrough` off: `tsc` owns them through `noUnusedLocals`, `noUnusedParameters` and `noFallthroughCasesInSwitch`. Prefix an intentionally unused parameter with `_`.
- Add a `files: ['**/*.{js,mjs,cjs}']` block with `extends: [tseslint.configs.disableTypeChecked]`.

## Major — Build, test and CI

- **Transpile-only tools (type stripping, esbuild, swc) do not type-check:** pair them with `tsc --noEmit` in CI and enable `isolatedModules`.
- **Use a dedicated `vitest.config.ts`; it takes priority over `vite.config.ts`.**
- **When sharing a Vite config, use `mergeConfig(viteConfig, defineConfig({ test: {...} }))` from `vitest/config`**; omitting it silently drops all Vite plugins.
- **Order CI cheapest first:** `eslint . --max-warnings 0`, `tsc --noEmit`, tests with coverage, then build. Pin Node with `actions/setup-node@v7` and `node-version-file: '.nvmrc'`.
