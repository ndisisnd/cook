// expect: typecheck TS2591 + lint @typescript-eslint/no-require-imports + lint @typescript-eslint/no-unsafe-call
const path: unknown = require('node:path');

export default path;
