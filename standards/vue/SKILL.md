---
name: vue
description: Vue 3 component standards. Use when writing or reviewing a .vue file, a composable or a server-rendered Vue app — template and URL injection, request isolation, props reactivity, watcher cleanup, one-way data flow, computed values and typed component APIs. Pinia, Vue Router, data fetching, type checking and component tests live in refs/.
metadata:
  targets: "Vue 3.5 (3.3 and 3.4 differences noted)"
  last_reviewed: 2026-12-23
  triggers:
    files:
      - '**/*.vue'
    keywords:
      - vue
      - vuejs
      - pinia
      - vue router
      - script setup
      - defineProps
      - defineEmits
      - defineModel
      - storeToRefs
      - onWatcherCleanup
      - vue-tsc
---

# Vue

This shelf covers Vue 3. It does not cover Vue 2: do not apply these rules to a project whose `vue` version is 2.x. In a Nuxt project the component rules below hold, but Nuxt's own conventions win for app creation, routing, server state and type checking.

Check the installed `vue` version before you touch props, because Vue 3.5 changed how destructured props behave.

## Tools first

Run the project's type-check script and its ESLint script, and fix what they report before reading on. Vue's recommended ESLint rules already catch missing `v-for` keys, direct prop mutation and side effects in computed values. Setup and limits: `refs/tooling.md`.

## Critical — Injection

- **Never build a component template from user input.** This covers the `template` option, `compile()` and any string that Vue compiles. A Vue template is code, so this runs whatever the user wrote. Pass user content as data and render it with `{{ }}`.
- **Never mount Vue on markup that may contain user content.** Without its own template, the app compiles the HTML already inside the mount element, including any `{{ }}` a user typed there. Mount on an empty element, or on a small element that holds no user content.
- **Validate a user-supplied URL before you bind it to `:href` or `:src`.** Vue escapes the attribute but leaves `javascript:` URLs in place. Parse the URL and allow only the schemes you need, such as `https:` and `mailto:`. Do this on the server before saving as well.
- **Use `v-html` only for HTML that a sanitizer has cleaned.** Use `{{ }}` for plain text. `v-html` inserts the string unescaped, and the lint rule is only a warning.
- **Never bind a user string to `:style` as a whole or to an event attribute such as `onclick`.** To let users choose a style, use the object form with named properties and validated values, such as `:style="{ color: safeColor }"`.

## Critical — Server rendering

- **Create the app, the router and the store inside a function that runs for each request.** Never keep user state in a `ref`, a `reactive` object or a store at module level in server-rendered code. The server loads a module once, so the next visitor sees the previous visitor's data.

## Critical — Reactivity of props

- **Pass a prop to a composable or a watcher as a getter.** `useThing(foo)` and `ref(foo)` compile without a warning and copy the value once, so later changes are lost. Inside the composable, accept `MaybeRefOrGetter<T>` and read the input with `toValue()` (since Vue 3.3) inside a `computed` or a watcher.

```ts
const { userId = 'me' } = defineProps<{ userId?: string }>()
const user = useUser(() => userId) // not useUser(userId)
watch(() => userId, reload)
```

- **Destructure `defineProps()` directly only on Vue 3.5 or later.** There the variables and their defaults stay reactive in the same `<script setup>`. On 3.4 and earlier the same line gives constants: use `const props = defineProps<…>()`, `withDefaults()` for defaults, and `() => props.userId`.
- **Do not destructure a `props` variable or a `reactive()` object.** `const { a } = props` loses reactivity in every version. Read `props.a`, or use `toRefs()`.

## Critical — Stale async work and cleanup

- **Cancel the previous request when a watcher runs again, and register the cleanup before the first `await`.** Otherwise a slow old response can overwrite a newer one. `onWatcherCleanup()` (since Vue 3.5) does nothing after an `await` except warn in development. On earlier versions, use the `onCleanup` argument that the watcher callback receives. Register that one before the `await` too, or it can miss the change it was meant to handle.

```ts
watch(() => userId, async (id) => {
  const controller = new AbortController()
  onWatcherCleanup(() => controller.abort())
  const res = await fetch(`/api/users/${encodeURIComponent(id)}`, { signal: controller.signal })
  user.value = parseUser(await res.json()) // also handle AbortError and failed responses
})
```

- **Remove every listener, timer and subscription in `onUnmounted`**, and add the ones that need the DOM in `onMounted`. `onUnmounted` does not run during server rendering, so a timer started directly in setup leaks on the server.
- **Create watchers and call composables synchronously during setup.** Vue does not stop a watcher that is created in a callback or after an `await` in an ordinary async function, so it keeps running after the component is gone.

## Critical — One-way data flow

- **Never assign to a prop, and never change an object or array received as one.** Vue does not warn about the nested case, and the change silently reaches the parent's data. Emit an event instead, or use `defineModel<T>()` (since Vue 3.4) for a value that the parent binds with `v-model`.
- **Copy a prop on purpose when the user edits a draft**, then emit the finished draft. `structuredClone()` throws on a Vue reactive object: copy the fields you need, or clone plain data with `structuredClone(toRaw(props.item))`.

## Major — Derived state

- **Derive state with `computed`, not with a watcher that writes to another `ref`.** Keep watchers for side effects such as requests and storage.
- **Keep a `computed` getter pure:** no assignments, no requests and no DOM work. `sort()` and `reverse()` change the source array, so copy it first: `[...items].sort()`.

## Major — Component style

- **Write new components with `<script setup lang="ts">` and type-based `defineProps<…>()` and `defineEmits<…>()`.** In a JavaScript project, use the runtime declarations instead. When you edit an Options API file, keep its style, and do not convert it unless the user asks.
- **Give each `v-for` item a unique string or number key from the data, not its index, and do not put `v-if` on the same element.** Filter the list in a `computed`, or put the `v-if` on a wrapping `<template>`.
