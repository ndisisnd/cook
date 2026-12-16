---
last_reviewed: 2026-12-16
---
# React Tooling

The lint and type-check kit is the web stack: copy `stacks/web/eslint.config.js` and `stacks/web/tsconfig.json`. In Next.js, `eslint-config-next` already registers `eslint-plugin-react-hooks`; do not register it twice. This file adds only the build setup.

## Major — React Compiler setup

React Compiler 1.0 is stable and off by default in every toolchain.

```ts
// vite.config.ts — Vite 8, @vitejs/plugin-react 6+
import react, { reactCompilerPreset } from '@vitejs/plugin-react';
import babel from '@rolldown/plugin-babel';
export default defineConfig({ plugins: [react(), babel({ presets: [reactCompilerPreset()] })] });
```

- **Install `@rolldown/plugin-babel`, `@babel/core`, and `babel-plugin-react-compiler` as dev dependencies** for the Vite compiler preset.
- **Next.js: set `reactCompiler: true` in `next.config.ts`** (off by default).
- **Vite exposes only `VITE_`-prefixed variables through `import.meta.env`.** Everything in the client bundle is public; keep secrets server-side.
