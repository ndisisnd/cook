// cook node kit 1.0.0 (Node 26, TypeScript 7, ESLint 10). This project owns its copy.
import js from '@eslint/js';
import { defineConfig, globalIgnores } from 'eslint/config';
import n from 'eslint-plugin-n';
import globals from 'globals';
import tseslint from 'typescript-eslint';

export default defineConfig([
  globalIgnores(['dist', 'coverage']),
  js.configs.recommended,
  tseslint.configs.strictTypeChecked,
  n.configs['flat/recommended-module'],
  {
    languageOptions: {
      globals: globals.node,
      parserOptions: { projectService: true, tsconfigRootDir: import.meta.dirname },
    },
    rules: {
      // `void p` does not handle a rejection: attach .catch() or use a helper that does.
      '@typescript-eslint/no-floating-promises': ['error', { ignoreVoid: false }],
      '@typescript-eslint/switch-exhaustiveness-check': 'error',
      'no-eval': 'error',
      'n/no-sync': ['error', { allowAtRootLevel: true }],
      'n/no-process-exit': 'error',
      'n/prefer-node-protocol': 'error',
      // tsc owns these (noUnusedLocals, noFallthroughCasesInSwitch, module resolution).
      '@typescript-eslint/no-unused-vars': 'off',
      'no-fallthrough': 'off',
      'n/no-missing-import': 'off',
    },
  },
  { files: ['**/*.{js,mjs,cjs}'], extends: [tseslint.configs.disableTypeChecked] },
]);
