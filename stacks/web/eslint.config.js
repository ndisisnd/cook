// cook web stack 0.1.0. Installed by copy; this project owns its copy.
import js from '@eslint/js';
import eslintReact from '@eslint-react/eslint-plugin';
import { defineConfig, globalIgnores } from 'eslint/config';
import reactHooks from 'eslint-plugin-react-hooks';
import globals from 'globals';
import tseslint from 'typescript-eslint';

export default defineConfig([
  globalIgnores(['dist', 'coverage', '.vitest']),
  js.configs.recommended,
  tseslint.configs.strictTypeChecked,
  eslintReact.configs['recommended-type-checked'],
  // Hook and React Compiler rules come from the React team's plugin, loaded last so it wins.
  reactHooks.configs.flat.recommended,
  {
    languageOptions: {
      globals: globals.browser,
      parserOptions: {
        projectService: { allowDefaultProject: ['*.config.js', '*.config.ts'] },
        tsconfigRootDir: import.meta.dirname,
      },
    },
    rules: {
      // Hooks: one owner (react-hooks), so each problem is reported once.
      '@eslint-react/error-boundaries': 'off',
      '@eslint-react/exhaustive-deps': 'off',
      '@eslint-react/purity': 'off',
      '@eslint-react/rules-of-hooks': 'off',
      '@eslint-react/set-state-in-effect': 'off',
      '@eslint-react/set-state-in-render': 'off',
      '@eslint-react/static-components': 'off',
      '@eslint-react/unsupported-syntax': 'off',
      '@eslint-react/use-memo': 'off',
      // Naming is a team choice, not a defect.
      '@eslint-react/naming-convention-context-name': 'off',
      '@eslint-react/naming-convention-id-name': 'off',
      '@eslint-react/naming-convention-ref-name': 'off',
      // tsc owns these (noUnusedLocals, noFallthroughCasesInSwitch, erasableSyntaxOnly).
      '@typescript-eslint/no-unused-vars': 'off',
      'no-fallthrough': 'off',
      '@typescript-eslint/no-namespace': 'off',
      // Not in any preset.
      'no-eval': 'error',
      '@typescript-eslint/switch-exhaustiveness-check': 'error',
      '@typescript-eslint/no-restricted-types': ['error', {
        types: {
          FC: 'Type the props parameter directly.',
          'React.FC': 'Type the props parameter directly.',
        },
      }],
      'no-restricted-syntax': ['error', {
        selector: 'ExportAllDeclaration',
        message: 'No export * barrels: they defeat tree-shaking. Export names explicitly.',
      }],
      'no-restricted-imports': ['error', {
        paths: [{
          name: '@testing-library/react',
          importNames: ['fireEvent'],
          message: 'Use userEvent from @testing-library/user-event.',
        }],
      }],
    },
  },
  { files: ['**/*.{js,mjs,cjs}'], extends: [tseslint.configs.disableTypeChecked] },
]);
