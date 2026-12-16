// cook graphql kit 1.0.0 (graphql-eslint 5, ESLint 10). This project owns its copy.
import graphql from '@graphql-eslint/eslint-plugin';
import { defineConfig } from 'eslint/config';

const schema = 'schema/**/*.graphql';
const operations = 'operations/**/*.graphql';

export default defineConfig([
  {
    files: ['**/*.graphql'],
    languageOptions: { parser: graphql.parser, parserOptions: { graphQLConfig: { schema, documents: operations } } },
    plugins: { '@graphql-eslint': graphql },
  },
  {
    files: [schema],
    rules: {
      ...graphql.configs['flat/schema-recommended'].rules,
      '@graphql-eslint/input-name': ['error', { checkInputType: true, caseSensitiveInputType: false }],
      '@graphql-eslint/no-scalar-result-type-on-mutation': 'error',
      '@graphql-eslint/strict-id-in-types': ['error', { exceptions: { suffixes: ['Payload', 'Connection', 'Edge'], types: ['PageInfo'] } }],
    },
  },
  // Includes require-selections (request `id`) and selection-set-depth (max 7).
  { files: [operations], rules: graphql.configs['flat/operations-recommended'].rules },
]);
