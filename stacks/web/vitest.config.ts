// cook web stack 0.2.0. Installed by copy; this project owns its copy.
// If the project has a vite.config.ts with plugins or aliases, merge it:
// export default mergeConfig(viteConfig, defineConfig({ test: { ... } })). A separate config drops them.
import react from '@vitejs/plugin-react';
import { defineConfig } from 'vitest/config';

export default defineConfig({
  plugins: [react()],
  test: {
    environment: 'jsdom',
    include: ['src/**/*.test.{ts,tsx}'],
    // Testing Library unmounts after each test only when afterEach is global.
    // Tests still import describe/it/expect from 'vitest'; tsconfig adds no global types.
    globals: true,
    restoreMocks: true,
    unstubGlobals: true,
    coverage: {
      provider: 'v8',
      include: ['src/**/*.{ts,tsx}'],
      exclude: ['src/**/*.test.{ts,tsx}'],
    },
  },
});
