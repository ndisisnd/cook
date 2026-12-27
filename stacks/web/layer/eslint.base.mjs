// cook web stack 0.6.0, layer base. cook owns this file: it is copied to .cook/web/ and the
// project's eslint.config spreads it first (`...cook`), so every project entry after it wins.
// Same rules as the stack's eslint.config.js; only the ignores, tsconfigRootDir and the default-project list differ.
import js from '@eslint/js';
import comments from '@eslint-community/eslint-plugin-eslint-comments/configs';
import eslintReact from '@eslint-react/eslint-plugin';
import vitest from '@vitest/eslint-plugin';
import { defineConfig, globalIgnores } from 'eslint/config';
import a11y from 'eslint-plugin-jsx-a11y-x';
import reactHooks from 'eslint-plugin-react-hooks';
import testingLibrary from 'eslint-plugin-testing-library';
import globals from 'globals';
import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import tseslint from 'typescript-eslint';

// Project bans. Each message says what to do instead.
const bans = [
  { selector: 'Decorator', message: 'No decorators: they are not standard JavaScript, and Node type stripping rejects them. Use a plain function.' },
  { selector: "CallExpression[callee.property.name='postMessage'][arguments.1.value='*']", message: "Pass the exact target origin to postMessage, never '*'." },
  { selector: "CallExpression[callee.object.name=/^(localStorage|sessionStorage)$/][callee.property.name='setItem'][arguments.0.value=/token|jwt|session|auth/i]", message: 'Session tokens go in HttpOnly cookies set by the server, never in browser storage.' },
  { selector: "MemberExpression[object.object.meta.name='import'][object.property.name='env'][property.name=/SECRET|PRIVATE|PASSWORD/]", message: 'VITE_* variables ship in the public bundle. Keep secrets on the server.' },
  { selector: 'FunctionDeclaration[id.name=/^use(Latest|Previous)$/], VariableDeclarator[id.name=/^use(Latest|Previous)$/]', message: 'Use useEffectEvent (React 19.2) instead of a ref helper.' },
  { selector: "CallExpression[callee.object.name='vi'][callee.property.name='stubGlobal'][arguments.0.value='fetch'], CallExpression[callee.object.name='vi'][callee.property.name='spyOn'][arguments.1.value='fetch']", message: 'Mock the network with MSW handlers (http.get, HttpResponse.json), not by stubbing fetch.' },
];
// This file lives in .cook/web/; the project root is two levels up.
const root = fileURLToPath(new URL('../..', import.meta.url));
// Root tool configs (vite.config.ts, eslint.config.js, ...) that no root tsconfig already names get
// typed linting from a default project. A file a tsconfig covers (Vite's tsconfig.node.json lists
// vite.config.ts) must not be in that list, or typescript-eslint reports it twice.
const rootFiles = readdirSync(root);
const tsconfigText = rootFiles.filter((f) => /^tsconfig.*\.json$/.test(f))
  .map((f) => readFileSync(join(root, f), 'utf8')).join('\n');
const defaultProject = rootFiles.filter((f) => /\.config\.(js|mjs|cjs|ts|mts|cts)$/.test(f) && !tsconfigText.includes(f));

// Curated `export *` barrels are fine in index files only.
const noExportAll = { selector: 'ExportAllDeclaration', message: 'export * belongs only in an index.ts barrel. Elsewhere, export names explicitly.' };

export default defineConfig([
  globalIgnores(['dist', 'coverage', '.vitest', 'test-results', 'playwright-report', '.cook']),
  { linterOptions: { reportUnusedDisableDirectives: 'error', reportUnusedInlineConfigs: 'error' } },
  js.configs.recommended,
  tseslint.configs.strictTypeChecked,
  eslintReact.configs['recommended-type-checked'],
  // Hook and React Compiler rules come from the React team's plugin, loaded last so it wins.
  reactHooks.configs.flat.recommended,
  comments.recommended,
  {
    languageOptions: {
      globals: globals.browser,
      parserOptions: {
        projectService: { allowDefaultProject: defaultProject },
        tsconfigRootDir: root,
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
      // Suppressions: next line only, always with a reason (`-- why`).
      '@eslint-community/eslint-comments/require-description': 'error',
      '@eslint-community/eslint-comments/no-use': ['error', { allow: ['eslint-disable-next-line'] }],
      // Not in any preset.
      'no-eval': 'error',
      '@typescript-eslint/switch-exhaustiveness-check': 'error',
      '@typescript-eslint/no-unsafe-type-assertion': 'error',
      '@typescript-eslint/no-restricted-types': ['error', {
        types: {
          FC: 'Type the props parameter directly.',
          'React.FC': 'Type the props parameter directly.',
        },
      }],
      'no-restricted-syntax': ['error', noExportAll, ...bans],
      'no-restricted-properties': ['error', {
        object: 'vi',
        property: 'clearAllMocks',
        message: 'Vitest 5 clears mocks before each test. Set return values in the test or in beforeEach.',
      }],
    },
  },
  { files: ['**/index.{ts,tsx}'], rules: { 'no-restricted-syntax': ['error', ...bans] } },
  { files: ['**/*.{jsx,tsx}'], extends: [a11y.configs.recommended] },
  {
    files: ['**/*.test.{ts,tsx}'],
    extends: [testingLibrary.configs['flat/react'], vitest.configs.recommended],
    rules: {
      'testing-library/prefer-user-event': 'error',
      'testing-library/prefer-user-event-setup': 'error',
      'vitest/require-mock-type-parameters': 'error',
      // Partial mocks may cast through unknown (`as unknown as Repo`). Production code may not.
      '@typescript-eslint/no-unsafe-type-assertion': 'off',
    },
  },
  // Playwright fixtures call a function named `use`. It is not a React hook.
  { files: ['e2e/**/*.ts'], rules: { 'react-hooks/rules-of-hooks': 'off' } },
  { files: ['**/*.{js,mjs,cjs}'], extends: [tseslint.configs.disableTypeChecked, eslintReact.configs['disable-type-checked']] },
]);
