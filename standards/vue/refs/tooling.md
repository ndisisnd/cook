---
last_reviewed: 2026-12-23
---

# Vue Tooling and Tests

Use this ref for type checking, linting, code search and component tests. Keep the tools the project already has. In a Nuxt project, type check with Nuxt's own command.

## Critical — Type checking

- **Type check with `vue-tsc`, not plain `tsc`.** `tsc` cannot read `.vue` files. With the usual `*.vue` type declaration it passes and checks nothing inside them.
- **Do not upgrade the `typescript` package to version 7 while the project uses `vue-tsc` 3.** `vue-tsc` 3.4.4, the latest version at the time of `last_reviewed`, crashes on start with TypeScript 7. Keep `typescript` on version 6, as Vue's official project template does.
- **Run `vue-tsc --build` when the root `tsconfig.json` only lists `references`.** In that layout `vue-tsc --noEmit` checks no files and still succeeds. Prefer the project's own `type-check` script.

## Major — Linting and code search

- **Lint `.vue` files with `eslint-plugin-vue`.** Use `flat/recommended` for a new setup, and keep the preset an existing project has. For TypeScript, set the TypeScript parser as `parserOptions.parser` for `.vue` files.
- **Turn on `vue/no-setup-props-reactivity-loss` as a warning.** No preset includes it. It catches a prop passed by value to a composable or a `ref()`. It also flags deliberate one-time copies, so do not make it an error.

```js
import vue from 'eslint-plugin-vue'
import ts from 'typescript-eslint'
export default [
  ...vue.configs['flat/recommended'],
  { files: ['**/*.vue'], languageOptions: { parserOptions: { parser: ts.parser } },
    rules: { 'vue/no-setup-props-reactivity-loss': 'warn' } },
]
```

- **Do not trust an empty ast-grep result on `.vue` files.** By default ast-grep skips them without a warning. If the project uses ast-grep, add `languageGlobs: { html: ["*.vue"] }` to `sgconfig.yml`. It then reads the script blocks: TypeScript rules match only `lang="ts"` blocks. Leave template checks to ESLint.

## Major — Component tests

- **Use the project's test library; when there is none, use `@vue/test-utils`.** Test what the user sees and the events the component emits, not its internal variables.
- **Await every action that changes the page:** `await wrapper.trigger('click')`, `setValue()` and `setProps()`. Vue updates the DOM later, so an assertion without `await` reads the old text. Use `flushPromises()` after a mocked request.
- **Mount a component that has a top-level `await` inside `<Suspense>`.** Without it, the component renders nothing.
- **Use `createTestingPinia()` for component tests and a real Pinia for store tests.** It replaces actions with stubs by default, so a store test against it proves nothing. Set `stubActions: false` when the component test needs the action to run.
- **Pass `createSpy: vi.fn` to `createTestingPinia()` when Vitest runs without `globals: true`.** Otherwise it throws.
- **Match `@pinia/testing` to the installed Pinia.** Version 2 needs Pinia 4.1.1 or later; Pinia 3 uses version 1.
