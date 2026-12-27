// expect: lint @eslint-community/eslint-comments/require-description
export function run(code) {
  // eslint-disable-next-line no-eval
  return eval(code);
}
