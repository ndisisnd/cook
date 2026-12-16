# Web stack migration (0.2.0)

Where every rule from the old shelves went. Checked 2026-12-12; updated for 0.2.0 on 2026-12-17.
Rule numbers (S*n*) are the 0.2.0 `SKILL.md` numbers. The 0.1.x numbers are mapped in "0.2.0 changes" below.

## Linter decision: ESLint

Both linters ran on the same 31 lint fixtures (`fixtures/bad/`), each with every matching rule on.

| | Biome 2.6 | ESLint 10 + typescript-eslint 8 + react-hooks 7 + @eslint-react 5 |
|---|---|---|
| Fixtures caught | 21 / 31 | 31 / 31 |
| Missed | unsafe `any` use, `no-deprecated`, string `setTimeout`, switch with `default`, refs in render, purity, prop mutation, set-state-in-effect, `Context.Provider`, leaked interval | none |
| False alarm on good code | `noJsxPropsBind` | none |
| Lint, whole fixture project / one file | 0.02 s / – | 1.5 s / 0.8 s |
| Packages | 1 | 6 |

- **Why ESLint:** it catches the React Compiler rules and unsafe `any` use. Biome's type-aware rules are still "nursery". 0.8 s per edited file is fast enough for a post-edit hook.
- **TypeScript 7:** typescript-eslint 8 needs the TS 6 API (its peer range is `typescript <6.1`; re-checked 2026-12-14 on 8.75.0). `stack.json` installs `typescript` as `@typescript/typescript6` and TS 7 as `@typescript/native`. `tsc` reports 7.0.2; `tsc6` sits beside it. Confirmed working.
- **0.1.1 pin:** `@typescript/native` is `~7.0.2`, not `^7.0.2`. The caret range would install TypeScript 7.1 on its release day, untested. 7.1 moves in with stack 0.2.0, after it passes `test.mjs` and typescript-eslint or Oxlint supports it (plan decision D6).
- **Accessibility:** the official `eslint-plugin-jsx-a11y` (6.10.2) still peers only up to ESLint 9. Its eslint-community fork `eslint-plugin-jsx-a11y-x` 0.2.1 peers `^9 || ^10` and runs in 0.2.0 on `.jsx`/`.tsx` files. It checks labels, keyboard handlers, `alt` and ARIA. Focus management, zoom, motion and colour stay in the skill (S13). It is version 0.x, so watch it for false alarms.
- **Oxlint** (type-aware through tsgo) was not tested. It is still the open check T7 in the v1.3.0 plan.

## 0.2.0 changes

- **New lint plugins** (all peer ESLint 10, versions checked on npm 2026-12-17): `eslint-plugin-testing-library` 7.16.3 (`flat/react`, `prefer-user-event`, `prefer-user-event-setup`), `@vitest/eslint-plugin` 1.6.28 (`recommended`, `require-mock-type-parameters`), `@eslint-community/eslint-plugin-eslint-comments` 4.8.1, `eslint-plugin-jsx-a11y-x` 0.2.1. `msw` 3.0.11 joins `devDependencies` for the good fixture.
- **New core checks:** `reportUnusedDisableDirectives` and `reportUnusedInlineConfigs` at `error`; `no-unsafe-type-assertion` (off in test files, so a partial mock may cast through `unknown`); `no-restricted-properties` on `vi.clearAllMocks`; six `no-restricted-syntax` bans (decorators, `postMessage(…, '*')`, tokens in browser storage, `import.meta.env.*SECRET*`, `useLatest`/`usePrevious`, stubbing `fetch`). TypeScript 7.0.2 with `erasableSyntaxOnly` lets decorators through, so the selector is needed.
- **`export *`** is allowed in `index.ts`/`index.tsx` barrels (user decision). Everywhere else it stays banned. `fixtures/good/index.ts` proves the allowed form.
- **`fireEvent`** is now caught by `testing-library/prefer-user-event`; the `no-restricted-imports` entry is gone.
- **Rules that left `SKILL.md`** (0.1.x number → check): S2 removed TS options → tsc 7 errors. S4 `enum` → TS1294. S16 suppression discipline → eslint-comments rules plus `reportUnusedDisableDirectives`. S18 `vi.clearAllMocks` → Vitest 5 default plus `no-restricted-properties`. S19 await assertions → `no-floating-promises` plus `vitest/valid-expect`. S20 run from the root and ignore `.vitest/` → Heph runs commands from the root; the `.vitest/` line waits for the planned `gitignore` manifest field.
- **Rules merged:** S11 (`useSyncExternalStore`) into S5; S23 (`userEvent.setup`) into S15. MSW 3's "no longer patches timers" note was dropped (no action follows from it).
- **Renumbered** (0.1.x → 0.2.0): 1→1, 3→2, 5→3, 6→4, 7→5, 8→6, 9→7, 10→8, 12→9, 13→10, 14→11, 15→12, 17→13, 21→14, 22→15, 24→16, 25→17.

## Buckets

- **Config:** a tool enforces it. The setting or rule is named; `fixtures/bad/` proves it.
- **S*n*:** kept as rule *n* in `SKILL.md`.
- **Drop:** Claude does this unprompted, or it is style.
- **Later:** outside web stack 0.1.0 (server, Node, library, SSR, Next.js, Jest).

## typescript/SKILL.md

| Rule | Bucket | Where or why |
|---|---|---|
| Explicit types on public declarations | Later | Library stack (`isolatedDeclarations`). App code infers. |
| Avoid `any` | Config | `no-explicit-any`, `no-unsafe-*` |
| No `Function` type | Config | `no-unsafe-function-type` |
| `interface` vs `type` | Drop | Style |
| `strict` on | Config | TS 7 default (TS7006) |
| Stepwise strict flip for legacy repos (2 rules) | Later | Migrating old repos |
| No non-null `!` | Config | `no-non-null-assertion` |
| Erasable syntax only | Config | `erasableSyntaxOnly` (TS1294) |
| `as const` object instead of `enum` | Config | `erasableSyntaxOnly` (TS1294); pattern in `fixtures/good/status.ts` |
| Constrain generics; narrow with guards; utility types; `satisfies` | Drop | Default practice |
| `readonly`, `as const` | Drop | Style; no low-noise rule |
| Discriminant unions; switch on it | Drop | Default practice |
| `never` default for exhaustive switch | Config | `switch-exhaustiveness-check` |
| Brands for mixable IDs | Drop | Judgment Claude makes |
| External data untrusted; schema validation | Config + S3 | `no-unsafe-type-assertion` bans the cast |
| No untrusted data in HTML / URL sinks | S9, S10 | |
| No untrusted data in SQL / shell / paths | Later | Server |
| No hardcoded secrets | Config + S11 | selector bans `import.meta.env.*SECRET*` |
| Never log secrets | Drop | Default practice |
| Arrow callbacks, declared exports, named exports | Drop | Style |
| `import type` | Config | `verbatimModuleSyntax` (TS1484) |
| `async/await`; `Promise.all`; no `.then().catch()` | Drop | Default practice |
| `catch (e: unknown)` | Config | strict `useUnknownInCatchVariables` (TS18046) |
| Explicit visibility; composition; constructor injection | Drop | Default practice |
| No parameter properties | Config | `erasableSyntaxOnly` |
| `?.` and `??` | Drop | Default practice |
| Run typecheck, lint, tests after edits | Drop | Heph hooks run `commands` |
| No `require()` | Config | `no-require-imports`, TS2591 |
| No empty interfaces | Config | `no-empty-object-type` |
| No unsafe mock casts | Config + S17 | `vitest/require-mock-type-parameters` |
| No `@ts-ignore` | Config | `ban-ts-comment` |
| No file-wide `eslint-disable` | Config | `eslint-comments/no-use`, `no-unlimited-disable`, `require-description`; `reportUnusedDisableDirectives: error` |
| No `eval`, `Function()`, string timers | Config | `no-eval`, `no-implied-eval` |

## typescript/refs/tooling.md

| Rule | Bucket | Where or why |
|---|---|---|
| Strictness flags (`noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`, `noImplicitReturns`, `noImplicitOverride`, `noFallthroughCasesInSwitch`, `noUnused*`) | Config | `tsconfig.json` |
| Node service tsconfig; `rootDir` trap; `nodenext` | Later | Node stack |
| Bundled app: bundler resolution, `noEmit`, `types` | Config | `module: preserve`, `noEmit`, `types: ["vite/client"]` |
| Library: `declaration`, `isolatedDeclarations`; tsdown | Later | Library stack |
| `types` must list globals | S2 | |
| `.ts` extensions in imports | Config | `allowImportingTsExtensions` |
| Removed TS 6/7 options; no `ignoreDeprecations` | Config | tsc 7 reports them as errors |
| `paths` vs `package.json` imports | Later | Node stack |
| typescript-eslint needs the TS 6 API; keep TS 6 alias | S1 | Also `stack.json` |
| Flat config; `defineConfig`; `strictTypeChecked` + `projectService`; `disableTypeChecked` for JS | Config | `eslint.config.js` |
| `switch-exhaustiveness-check`; unused vars | Config | Lint rule; unused moved to tsc |
| Suppress `no-unsafe-*` per line with reason | Config | `eslint-comments/require-description`, `no-use` |
| `node file.ts`, `tsx` | Later | Node stack |
| Transpile-only tools need `tsc --noEmit` | Config | `commands.typecheck` |
| Dedicated `vitest.config.ts`; coverage `v8` | Config | `vitest.config.ts` |
| `mergeConfig` with a Vite config | S14 | Still current in Vitest 5 |
| `globals` + `vitest/globals` types | Config | `globals: true` (Testing Library cleanup), no global types |
| Jest (4 rules) | Later | Stack uses Vitest |
| CI order; `--max-warnings 0`; pinned Node | Config / Later | `commands.lint` has `--max-warnings 0`; CI is Heph's |

## typescript/refs/testing.md

| Rule | Bucket | Where or why |
|---|---|---|
| Typed mocks with `satisfies`; partial mock via `unknown`; typed fixtures | Config + S17 | `vitest/require-mock-type-parameters`; `no-unsafe-type-assertion` is off in test files |
| `vi.mocked()` | Drop | Default practice |
| Await `rejects` / `resolves` | Config | `no-floating-promises`, `vitest/valid-expect`; Vitest 5 fails it too |
| Co-locate tests | Config | `testFiles`, `test.include` |
| Reset state in `beforeEach`; no shared mock state | Config | Vitest 5 `clearMocks` default; `no-restricted-properties` bans `vi.clearAllMocks` |
| Behaviour names; read code before mocking; import error constants | Drop | Default practice |
| No private-method tests | S17 | |

## typescript/refs/security.md

| Rule | Bucket | Where or why |
|---|---|---|
| Boundary values are `unknown`; parse, never cast | Config + S3 | `no-unsafe-type-assertion` |
| Zod 3 deprecated APIs | Config | `no-deprecated`. Zod itself is not in the stack. |
| Query-string shapes; validated `process.env`; JWT; RBAC; child process | Later | Server |
| ReDoS lint (`eslint-plugin-regexp`) | Later | Add if a project parses user regex input |

## react/SKILL.md

| Rule | Bucket | Where or why |
|---|---|---|
| Exhaustive deps; never suppress | Config | `react-hooks/exhaustive-deps` |
| `useEffect` only for external sync | S5 | Partly `react-hooks/set-state-in-effect` |
| Effects clean up | Config | `@eslint-react/web-api-no-leaked-*` |
| `AbortController` / `ignore` flag | Config + S6 | `@eslint-react/web-api-no-leaked-fetch` (abort half) |
| Hook call rules | Config | `react-hooks/rules-of-hooks` |
| No `ref.current` in render | Config | `react-hooks/refs` |
| Lazy state init; `useTransition` | Drop | Default practice |
| No new memoization with the compiler | S4 | |
| `useEffectEvent` | S7 | |
| Function components; one component per file; ~250 lines; prop drilling; `useId` not for keys | Drop | Default practice |
| No nested components | Config | `@eslint-react/no-nested-component-definitions` |
| No index keys | Config | `@eslint-react/no-array-index-key` |
| Ternary over `&&` | Config | `@eslint-react/no-leaked-conditional-rendering` |
| Accessible custom widgets | Config + S13 | `jsx-a11y-x` recommended |
| Error boundaries | Drop | Default practice |
| Actions, `useActionState`, `useFormStatus`, `useOptimistic`; `use(promise)` | S8 | |
| `<Context>` not `.Provider` | Config | `@eslint-react/no-context-provider` |
| `<Activity>` | Drop | Niche; misuse loses state, not data |
| `ref` as prop, no `forwardRef` | Config | `@eslint-react/no-forward-ref` |
| DOMPurify before `dangerouslySetInnerHTML` | Config + S9 | `@eslint-react/dom-no-dangerously-set-innerhtml` |
| Tokens in `HttpOnly` cookies; client checks are UX | Config + S11 | selector bans token `setItem` in browser storage |
| No `javascript:` URLs | Config + S10 | `@eslint-react/dom-no-script-url` (literals only) |
| No `eval` / `new Function` | Config | `no-eval`, `no-implied-eval` |
| No `React.FC` | Config | `no-restricted-types` |
| `ReactNode` children; no global `JSX` | Config | TS2503 with `@types/react` 19 |
| `useRef` needs an argument | Config | TS2554 |
| `Ref` prop types; `ComponentProps*`; union props | Drop | Default practice |
| Never mutate state or props | Config | `react-hooks/immutability` |
| Pure render | Config | `react-hooks/purity` |
| Hoist static objects | Drop | Compiler does it |
| `export *` only in curated `index.ts` barrels | Config | `no-restricted-syntax`, allowed in `index.{ts,tsx}` (user decision, 0.2.0) |

## react/refs/hooks.md

| Rule | Bucket | Where or why |
|---|---|---|
| `ignore` flag for async effects | S6 | |
| `useEffectEvent` rules (5); no `useLatest`; callback props in custom hooks | Config + S7 | Calls outside effects: `rules-of-hooks`; selector bans `useLatest`/`usePrevious` |
| `useSyncExternalStore` (3) | S5 | |
| `useLayoutEffect` only for measuring | Drop | Default practice |
| Storage in `useState` init breaks hydration | Later | SSR |
| `try/catch` around storage | Drop | Default practice |
| Cleanup for listeners, timers, observers | Config | `@eslint-react/web-api-no-leaked-*` |
| Primitive effect inputs | Drop | `exhaustive-deps` exposes it |
| No `usePrevious` ref | Config | `react-hooks/refs`; selector bans `usePrevious` |

## react/refs/testing.md

| Rule | Bucket | Where or why |
|---|---|---|
| Behaviour over implementation; query priority; `findBy`/`queryBy`; no manual `act` | Config + S15 | testing-library `flat/react` (`prefer-find-by`, `prefer-presence-queries`, `no-unnecessary-act`) |
| `userEvent.setup()`; fake timers with `advanceTimers` | Config + S15 | `testing-library/prefer-user-event-setup` |
| No `fireEvent` | Config | `testing-library/prefer-user-event` |
| `waitFor` without side effects; no shallow render; AAA; snapshots small; restore timers | Drop | Default practice |
| Cover all P0 flows | Drop | Heph's gates own coverage |
| Mock heavy libraries at the module; `renderWithProviders`; fresh `QueryClient` | Drop | Project-specific |
| MSW for all network; `http`/`HttpResponse`; lifecycle; MSW 3 changes | Config + S16 | selector bans stubbing `fetch`; MSW 3.0.11 in `devDependencies` |
| Error states via `HttpResponse` | Drop | Default practice |
| axe checks | Later | Needs `vitest-axe` |

## react/refs/tooling.md

| Rule | Bucket | Where or why |
|---|---|---|
| Vite, not CRA; StrictMode | Drop | Default practice |
| React Compiler setup (Vite 8, `@rolldown/plugin-babel`, older plugin) | Later | The project owns `vite.config.ts` |
| Only `VITE_*` vars reach the client | Config + S11 | selector bans `import.meta.env.*SECRET*` |
| Next.js compiler flag; `eslint-config-next` | Later | Next.js |
| Fix compiler lint findings; react-hooks 7 `recommended` | Config | `reactHooks.configs.flat.recommended` |
| No new memoization in compiled code | S4 | |
| `recommended-latest` | Drop | Experimental |
| Never disable `exhaustive-deps` | Config | `eslint-comments/require-description` |

## react/refs/security.md

| Rule | Bucket | Where or why |
|---|---|---|
| DOMPurify; no mutation after sanitizing | S9 | |
| Protocol allowlist; `data:` unsafe; `location`/`window.open` | S10 | |
| DOMPurify hardening (clobbering, data attributes); Trusted Types | Later | Add when a project renders user HTML |
| No `eval`, string timers | Config | `no-eval`, `no-implied-eval` |
| No `document.write` | Drop | Default practice |
| `postMessage` origins | Config + S12 | selector bans `postMessage(…, '*')` |
| SRI; iframe sandbox; third-party tags | Later | Not used by Vite bundles in 0.1 |
| Token storage; client permission checks | Config + S11 | selector bans token `setItem` |
| CSRF header; auth context | Later | Server and auth design |
| Escape serialized SSR state | Later | SSR |

## global/SKILL.md (security only)

| Rule | Bucket | Where or why |
|---|---|---|
| Validate untrusted input | S3 | |
| Explicit errors with context; no leaked details | Drop | Default practice |
| Fail closed; structured logs; SQL; tenant scope; DTOs; CORS | Later | Server |
| Clean up resources | Config + S6 | `web-api-no-leaked-*` |
| No hardcoded secrets; token storage | S11 | |
| LLM output untrusted | Later | No LLM feature in 0.1 |
| Labels, keyboard, contrast | Config + S13 | `jsx-a11y-x` |

## css/SKILL.md (floor only)

| Rule | Bucket | Where or why |
|---|---|---|
| Reflow, zoom, `rem` | S13 | |
| Visible focus | S13 | |
| Reduced motion; not by colour alone; contrast | S13 | |
| No untrusted input in CSS | S10 | |
