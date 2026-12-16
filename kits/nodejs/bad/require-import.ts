// expect: lint @typescript-eslint/no-require-imports
export const fs: unknown = require('node:fs');
