// expect: lint no-eval
export function compute(expression: string): unknown {
  return eval(expression);
}
