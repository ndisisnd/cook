import { defineConfig } from 'vitest/config';

export default defineConfig({
  cacheDir: '.vite',
  test: { environment: 'jsdom', globals: false, setupFiles: ['tests/setup.ts'], testTimeout: 20_000 },
});
