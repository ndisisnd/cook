// expect: lint @eslint-community/eslint-comments/disable-enable-pair + lint @eslint-community/eslint-comments/no-use
/* eslint-disable no-eval -- legacy module */
export function run(code: string): unknown {
  return eval(code);
}
