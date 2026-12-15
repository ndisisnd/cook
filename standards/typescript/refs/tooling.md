---
last_reviewed: 2026-12-15
---

# TypeScript Tooling

## tsconfig

TypeScript 6.0 and 7.0 defaults: `strict` is `true`, `types` is `[]`, `target` is the latest stable ECMAScript version (es2025 at the time of `last_reviewed`), `rootDir` is the `tsconfig.json` folder, `esModuleInterop` cannot be `false`. `strict` omits the checks below — add them explicitly.

Node.js service or CLI (Node 26, emitted by `tsc`). No `target` or `lib`: the default tracks the latest stable ECMAScript, which Node 26 supports. Pin one only for an older runtime, and never below what it supports (`es2024` hides ES2025 APIs Node 26 has):

```json
{
  "compilerOptions": {
    "module": "nodenext", "types": ["node"],
    "rootDir": "./src", "outDir": "./dist",
    "strict": true,
    "noUncheckedIndexedAccess": true,
    "exactOptionalPropertyTypes": true,
    "noImplicitReturns": true,
    "noImplicitOverride": true,
    "noFallthroughCasesInSwitch": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "verbatimModuleSyntax": true,
    "isolatedModules": true,
    "erasableSyntaxOnly": true,
    "rewriteRelativeImportExtensions": true,
    "resolveJsonModule": true,
    "skipLibCheck": true
  },
  "include": ["src"]
}
```

- Bundled app (Vite, Next.js, esbuild): `"module": "preserve"` (implies bundler resolution), `"noEmit": true`, `"allowImportingTsExtensions": true`, `"types"` for the target runtime (e.g. `["vite/client"]`). Keep the strictness flags. This matches `stacks/web`; an existing `module: esnext` + `moduleResolution: bundler` config also works, so change it only on its own.
- Library: add `"declaration": true`, `"isolatedDeclarations": true`.

**Non-obvious traps:**

- `nodenext` for code Node.js loads directly; `preserve` for bundled code. `moduleResolution: node10` is deprecated; `classic` is removed in 6.0.
- Without `"types": ["node"]`, `process`, `Buffer`, and `node:` imports error. Do not add `"vitest/globals"`: tests import their APIs from `vitest` (see Vitest below).
- Without `"rootDir": "./src"`, output lands in `dist/src/`.
- `erasableSyntaxOnly` rejects `enum`, runtime `namespace`, parameter properties, `import =`. Enable for code run by Node.js type stripping.
- Relative imports carry the real extension: write `./user.ts`; `rewriteRelativeImportExtensions` emits `./user.js`. For `noEmit` projects use `allowImportingTsExtensions`.
- `verbatimModuleSyntax`: a type imported without `import type` is a compile error.
- Removed or deprecated in 6.0 (hard errors in 7.0): `baseUrl`, `outFile`, `target: es5`, `downlevelIteration`, `module: amd|umd|system|none`, `esModuleInterop: false`. Delete them; do not hide them with `ignoreDeprecations`.
- `paths` does not affect emitted output. Prefer `package.json` `"imports"` (`#/…`), which Node.js and `tsc` both resolve.

### TypeScript 7

TypeScript 7.0 (native compiler) has no stable programmatic API. typescript-eslint 8 (peer range `typescript <6.1`), `ts-jest`, and other tools importing `typescript` still need 6.x. Use 7 for `tsc`, keep 6 under the `typescript` name, and check `npx tsc --version` reports 7.x. Pin 7 with `~`, not `^`: a caret would install 7.1 untested on its release day. Same as `stacks/web` 0.1.1:

```json
"devDependencies": {
  "@typescript/native": "npm:typescript@~7.0.2",
  "typescript": "npm:@typescript/typescript6@^6.0.2"
}
```

## ESLint

Flat config only (`eslint.config.*`); no `.eslintrc.*`. `tseslint.config()` is deprecated — use `defineConfig` from `eslint/config`. `strictTypeChecked` already includes `recommended`, `recommendedTypeChecked`, and `strict`, and needs `projectService`:

Compose with `defineConfig(js.configs.recommended, tseslint.configs.strictTypeChecked, {...})`:

- `languageOptions.parserOptions: { projectService: true, tsconfigRootDir: import.meta.dirname }`.
- Add `@typescript-eslint/switch-exhaustiveness-check: 'error'` (in no preset).
- Turn `@typescript-eslint/no-unused-vars` and `no-fallthrough` off: `tsc` owns them through `noUnusedLocals`, `noUnusedParameters` and `noFallthroughCasesInSwitch`, so each problem is reported once. Prefix an intentionally unused parameter with `_`; `tsc` skips it.
- Add a `files: ['**/*.{js,mjs,cjs}']` block with `extends: [tseslint.configs.disableTypeChecked]`.

With `strict` off, `no-unsafe-*` is noisy — suppress per line with a reason, never globally.

## Build And Run Tools

- `node file.ts` for dev and scripts: native type stripping (stable in Node 24.12+), erasable syntax only, no type check. Use `tsx` for `paths` aliases or non-erasable syntax in legacy code.
- Library bundling: `tsdown` (tsup is unmaintained; `npx tsdown-migrate` converts configs).
- Transpile-only tools (esbuild, swc, type stripping): no type check — pair with `tsc --noEmit` in CI and enable `isolatedModules`.

## Vitest (default for new projects)

- Use a dedicated `vitest.config.ts`; it takes priority over `vite.config.ts`.
- When sharing a Vite config, use `mergeConfig(viteConfig, defineConfig({ test: {...} }))` from `vitest/config`; omitting it silently drops all Vite plugins.
- Coverage `provider: 'v8'`.
- Import `describe`/`it`/`expect`/`vi` from `vitest` in every test and add no global types to tsconfig. `globals: true` may stay on so Testing Library cleans up after each test; `"vitest/globals"` in `types` is only for tests that use the globals without importing them.
- Vitest 5 defaults `clearMocks` to `true`: it clears every mock's call history before each test and keeps the mocked behaviour. Do not add `vi.clearAllMocks()`. Set `restoreMocks: true` and `unstubGlobals: true` (both still default `false`). On Vitest 4, also set `clearMocks: true`.

## Jest (existing projects)

- Keep Jest where the repo uses it. Prefer `ts-jest` over Babel (Babel does not type-check).
- Import test APIs from `@jest/globals`. With `@types/jest`, match its major to Jest (`@types/jest@30` for Jest 30).

## CI

- Order cheapest first: `eslint . --max-warnings 0`, `tsc --noEmit`, test with coverage, build. Pin Node with `actions/setup-node@v4` `node-version-file: '.nvmrc'`.
