// expect: lint no-eval
export function compute(expression) {
  return eval(expression);
}
