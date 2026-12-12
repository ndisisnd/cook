// expect: lint @typescript-eslint/no-implied-eval
export function compile(body: string): unknown {
  return new Function(body);
}
