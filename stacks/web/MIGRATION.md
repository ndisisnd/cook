# Web stack migration (0.1.1)

Where every rule from the old shelves went. Checked 2026-12-12.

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
- **Accessibility:** `eslint-plugin-jsx-a11y` does not support ESLint 10, so accessibility stays in the skill (S17).
- **Oxlint** (type-aware through tsgo) was not tested. Re-check it in Part B.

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
| `as const` object instead of `enum` | S4 | |
| Constrain generics; narrow with guards; utility types; `satisfies` | Drop | Default practice |
| `readonly`, `as const` | Drop | Style; no low-noise rule |
| Discriminant unions; switch on it | Drop | Default practice |
| `never` default for exhaustive switch | Config | `switch-exhaustiveness-check` |
| Brands for mixable IDs | Drop | Judgment Claude makes |
| External data untrusted; schema validation | S5 | |
| No untrusted data in HTML / URL sinks | S12, S13 | |
| No untrusted data in SQL / shell / paths | Later | Server |
| No hardcoded secrets | S14 | |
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
| No unsafe mock casts | S25 | |
| No `@ts-ignore` | Config | `ban-ts-comment` |
| No file-wide `eslint-disable` | S16 | |
| No `eval`, `Function()`, string timers | Config | `no-eval`, `no-implied-eval` |

## typescript/refs/tooling.md

| Rule | Bucket | Where or why |
|---|---|---|
| Strictness flags (`noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`, `noImplicitReturns`, `noImplicitOverride`, `noFallthroughCasesInSwitch`, `noUnused*`) | Config | `tsconfig.json` |
| Node service tsconfig; `rootDir` trap; `nodenext` | Later | Node stack |
| Bundled app: bundler resolution, `noEmit`, `types` | Config | `module: preserve`, `noEmit`, `types: ["vite/client"]` |
| Library: `declaration`, `isolatedDeclarations`; tsdown | Later | Library stack |
| `types` must list globals | S3 | |
| `.ts` extensions in imports | Config | `allowImportingTsExtensions` |
| Removed TS 6/7 options; no `ignoreDeprecations` | S2 | |
| `paths` vs `package.json` imports | Later | Node stack |
| typescript-eslint needs the TS 6 API; keep TS 6 alias | S1 | Also `stack.json` |
| Flat config; `defineConfig`; `strictTypeChecked` + `projectService`; `disableTypeChecked` for JS | Config | `eslint.config.js` |
| `switch-exhaustiveness-check`; unused vars | Config | Lint rule; unused moved to tsc |
| Suppress `no-unsafe-*` per line with reason | S16 | |
| `node file.ts`, `tsx` | Later | Node stack |
| Transpile-only tools need `tsc --noEmit` | Config | `commands.typecheck` |
| Dedicated `vitest.config.ts`; coverage `v8` | Config | `vitest.config.ts` |
| `mergeConfig` with a Vite config | S21 | Still current in Vitest 5 |
| `globals` + `vitest/globals` types | Config | `globals: true` (Testing Library cleanup), no global types |
| Jest (4 rules) | Later | Stack uses Vitest |
| CI order; `--max-warnings 0`; pinned Node | Config / Later | `commands.lint` has `--max-warnings 0`; CI is Heph's |

## typescript/refs/testing.md

| Rule | Bucket | Where or why |
|---|---|---|
| Typed mocks with `satisfies`; partial mock via `unknown`; typed fixtures | S25 | |
| `vi.mocked()` | Drop | Default practice |
| Await `rejects` / `resolves` | Config + S19 | `no-floating-promises`; Vitest 5 fails it too |
| Co-locate tests | Config | `testFiles`, `test.include` |
| Reset state in `beforeEach`; no shared mock state | S18 | Vitest 5 clears mocks |
| Behaviour names; read code before mocking; import error constants | Drop | Default practice |
| No private-method tests | S25 | |

## typescript/refs/security.md

| Rule | Bucket | Where or why |
|---|---|---|
| Boundary values are `unknown`; parse, never cast | S5 | |
| Zod 3 deprecated APIs | Config | `no-deprecated`. Zod itself is not in the stack. |
| Query-string shapes; validated `process.env`; JWT; RBAC; child process | Later | Server |
| ReDoS lint (`eslint-plugin-regexp`) | Later | Add if a project parses user regex input |

## react/SKILL.md

| Rule | Bucket | Where or why |
|---|---|---|
| Exhaustive deps; never suppress | Config | `react-hooks/exhaustive-deps` |
| `useEffect` only for external sync | S7 | Partly `react-hooks/set-state-in-effect` |
| Effects clean up | Config + S8 | `@eslint-react/web-api-no-leaked-*` |
| `AbortController` / `ignore` flag | S8 | |
| Hook call rules | Config | `react-hooks/rules-of-hooks` |
| No `ref.current` in render | Config | `react-hooks/refs` |
| Lazy state init; `useTransition` | Drop | Default practice |
| No new memoization with the compiler | S6 | |
| `useEffectEvent` | S9 | |
| Function components; one component per file; ~250 lines; prop drilling; `useId` not for keys | Drop | Default practice |
| No nested components | Config | `@eslint-react/no-nested-component-definitions` |
| No index keys | Config | `@eslint-react/no-array-index-key` |
| Ternary over `&&` | Config | `@eslint-react/no-leaked-conditional-rendering` |
| Accessible custom widgets | S17 | |
| Error boundaries | Drop | Default practice |
| Actions, `useActionState`, `useFormStatus`, `useOptimistic`; `use(promise)` | S10 | |
| `<Context>` not `.Provider` | Config | `@eslint-react/no-context-provider` |
| `<Activity>` | Drop | Niche; misuse loses state, not data |
| `ref` as prop, no `forwardRef` | Config | `@eslint-react/no-forward-ref` |
| DOMPurify before `dangerouslySetInnerHTML` | Config + S12 | `@eslint-react/dom-no-dangerously-set-innerhtml` |
| Tokens in `HttpOnly` cookies; client checks are UX | S14 | |
| No `javascript:` URLs | Config + S13 | `@eslint-react/dom-no-script-url` (literals only) |
| No `eval` / `new Function` | Config | `no-eval`, `no-implied-eval` |
| No `React.FC` | Config | `no-restricted-types` |
| `ReactNode` children; no global `JSX` | Config | TS2503 with `@types/react` 19 |
| `useRef` needs an argument | Config | TS2554 |
| `Ref` prop types; `ComponentProps*`; union props | Drop | Default practice |
| Never mutate state or props | Config | `react-hooks/immutability` |
| Pure render | Config | `react-hooks/purity` |
| Hoist static objects | Drop | Compiler does it |
| No `export *` barrels | Config | `no-restricted-syntax` |

## react/refs/hooks.md

| Rule | Bucket | Where or why |
|---|---|---|
| `ignore` flag for async effects | S8 | |
| `useEffectEvent` rules (5); no `useLatest`; callback props in custom hooks | S9 | Calls outside effects: `rules-of-hooks` |
| `useSyncExternalStore` (3) | S11 | |
| `useLayoutEffect` only for measuring | Drop | Default practice |
| Storage in `useState` init breaks hydration | Later | SSR |
| `try/catch` around storage | Drop | Default practice |
| Cleanup for listeners, timers, observers | Config | `@eslint-react/web-api-no-leaked-*` |
| Primitive effect inputs | Drop | `exhaustive-deps` exposes it |
| No `usePrevious` ref | Config + S9 | `react-hooks/refs` |

## react/refs/testing.md

| Rule | Bucket | Where or why |
|---|---|---|
| Behaviour over implementation; query priority; `findBy`/`queryBy`; no manual `act` | S22 | |
| `userEvent.setup()`; fake timers with `advanceTimers` | S23 | |
| No `fireEvent` | Config | `no-restricted-imports` |
| `waitFor` without side effects; no shallow render; AAA; snapshots small; restore timers | Drop | Default practice |
| Cover all P0 flows | Drop | Heph's gates own coverage |
| Mock heavy libraries at the module; `renderWithProviders`; fresh `QueryClient` | Drop | Project-specific |
| MSW for all network; `http`/`HttpResponse`; lifecycle; MSW 3 changes | S24 | MSW 3.0.10 current |
| Error states via `HttpResponse` | Drop | Default practice |
| axe checks | Later | Needs `vitest-axe` |

## react/refs/tooling.md

| Rule | Bucket | Where or why |
|---|---|---|
| Vite, not CRA; StrictMode | Drop | Default practice |
| React Compiler setup (Vite 8, `@rolldown/plugin-babel`, older plugin) | Later | The project owns `vite.config.ts` |
| Only `VITE_*` vars reach the client | S14 | |
| Next.js compiler flag; `eslint-config-next` | Later | Next.js |
| Fix compiler lint findings; react-hooks 7 `recommended` | Config | `reactHooks.configs.flat.recommended` |
| No new memoization in compiled code | S6 | |
| `recommended-latest` | Drop | Experimental |
| Never disable `exhaustive-deps` | Config + S16 | |

## react/refs/security.md

| Rule | Bucket | Where or why |
|---|---|---|
| DOMPurify; no mutation after sanitizing | S12 | |
| Protocol allowlist; `data:` unsafe; `location`/`window.open` | S13 | |
| DOMPurify hardening (clobbering, data attributes); Trusted Types | Later | Add when a project renders user HTML |
| No `eval`, string timers | Config | `no-eval`, `no-implied-eval` |
| No `document.write` | Drop | Default practice |
| `postMessage` origins | S15 | |
| SRI; iframe sandbox; third-party tags | Later | Not used by Vite bundles in 0.1 |
| Token storage; client permission checks | S14 | |
| CSRF header; auth context | Later | Server and auth design |
| Escape serialized SSR state | Later | SSR |

## global/SKILL.md (security only)

| Rule | Bucket | Where or why |
|---|---|---|
| Validate untrusted input | S5 | |
| Explicit errors with context; no leaked details | Drop | Default practice |
| Fail closed; structured logs; SQL; tenant scope; DTOs; CORS | Later | Server |
| Clean up resources | Config + S8 | `web-api-no-leaked-*` |
| No hardcoded secrets; token storage | S14 | |
| LLM output untrusted | Later | No LLM feature in 0.1 |
| Labels, keyboard, contrast | S17 | |

## css/SKILL.md (floor only)

| Rule | Bucket | Where or why |
|---|---|---|
| Reflow, zoom, `rem` | S17 | |
| Visible focus | S17 | |
| Reduced motion; not by colour alone; contrast | S17 | |
| No untrusted input in CSS | S13 | |
