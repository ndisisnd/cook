// expect: lint @typescript-eslint/no-explicit-any
export function parse(input: any): unknown {
  return input;
}
