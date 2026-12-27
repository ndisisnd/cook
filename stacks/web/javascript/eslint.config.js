// cook web stack 0.6.0. Installed by copy; this project owns its copy.
import js from '@eslint/js';
import comments from '@eslint-community/eslint-plugin-eslint-comments/configs';
import eslintReact from '@eslint-react/eslint-plugin';
import vitest from '@vitest/eslint-plugin';
import { defineConfig, globalIgnores } from 'eslint/config';
import a11y from 'eslint-plugin-jsx-a11y-x';
import reactHooks from 'eslint-plugin-react-hooks';
import testingLibrary from 'eslint-plugin-testing-library';
import globals from 'globals';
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
// Curated `export *` barrels are fine in index files only.
const noExportAll = { selector: 'ExportAllDeclaration', message: 'export * belongs only in an index.js barrel. Elsewhere, export names explicitly.' };

export default defineConfig([
  globalIgnores(['dist', 'coverage', '.vitest', 'test-results', 'playwright-report', '**/*.d.ts']),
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
        // Only for a settings file in TypeScript, such as vite.config.ts.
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
      // Off for a settings file in TypeScript. On for JavaScript, below.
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
  { files: ['**/index.{js,jsx}'], rules: { 'no-restricted-syntax': ['error', ...bans] } },
  { files: ['**/*.jsx'], extends: [a11y.configs.recommended] },
  {
    files: ['**/*.test.{js,jsx,mjs}'],
    extends: [testingLibrary.configs['flat/react'], vitest.configs.recommended],
    rules: {
      'testing-library/prefer-user-event': 'error',
      'testing-library/prefer-user-event-setup': 'error',
    },
  },
  // Playwright fixtures call a function named `use`. It is not a React hook.
  { files: ['e2e/**/*.js'], rules: { 'react-hooks/rules-of-hooks': 'off' } },
  {
    files: ['**/*.{js,jsx,mjs,cjs}'],
    extends: [tseslint.configs.disableTypeChecked, eslintReact.configs['disable-type-checked']],
    rules: {
      // No type check reads these files, so ESLint does what tsc does in a TypeScript project.
      '@typescript-eslint/no-unused-vars': ['error', {
        args: 'all', argsIgnorePattern: '^_', destructuredArrayIgnorePattern: '^_', caughtErrors: 'none', ignoreRestSiblings: true,
      }],
      'no-fallthrough': 'error',
      // typescript-eslint's own check for code in strings needs types; these two do not.
      'no-implied-eval': 'error',
      'no-new-func': 'error',
    },
  },
  // JavaScript outside src/ is a tool that runs in Node.
  { files: ['**/*.{js,mjs,cjs}'], ignores: ['src/**'], languageOptions: { globals: globals.node } },
  { files: ['**/*.cjs'], languageOptions: { sourceType: 'commonjs', globals: globals.node }, rules: { '@typescript-eslint/no-require-imports': 'off' } },
]);
