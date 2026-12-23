<!-- Hand-maintained routing index. Keep in sync with SKILL.md frontmatter. -->
# vue Skills Index

## File Match (auto-check against the file you are editing)

| Skill | File pattern | Keywords |
| ----- | ------------ | -------- |
| **vue** | `**/*.vue` | vue, vuejs, pinia, vue router, vue-router, script setup, defineProps, defineEmits, defineModel, defineExpose, storeToRefs, useTemplateRef, onWatcherCleanup, v-model, v-html, vue-tsc |
| vue → state-and-routing ref | `**/stores/**/*.{ts,js}`, `**/router/**/*.{ts,js}`, `**/router.{ts,js}`, `content:pinia`, `content:vue-router` | pinia, defineStore, storeToRefs, vue router, vue-router, onBeforeRouteUpdate, navigation guard, vue query, vue-query, pinia colada |
| vue → tooling ref | `**/*.spec.{ts,js,tsx,jsx}`, `**/*.test.{ts,js,tsx,jsx}`, `**/__tests__/**`, `eslint.config.*`, `content:@vue/test-utils`, `content:@pinia/testing` | vue-tsc, eslint-plugin-vue, vue test utils, @vue/test-utils, createTestingPinia |

> Load `<SKILLS>/vue/SKILL.md` for any `.vue` file and for Vue 3 composables. Vue 2 is not covered. In a Nuxt project the component rules hold, but Nuxt's conventions win for app creation, routing, server state and type checking.
>
> Load `<SKILLS>/vue/refs/state-and-routing.md` when touching a Pinia store, Vue Router routes or guards, or data fetching with Vue Query or Pinia Colada.
>
> Load `<SKILLS>/vue/refs/tooling.md` when setting up or running `vue-tsc`, `eslint-plugin-vue` or ast-grep on `.vue` files, or when writing component tests.
