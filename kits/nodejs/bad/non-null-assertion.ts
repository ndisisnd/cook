// expect: lint @typescript-eslint/no-non-null-assertion
export function first(xs: string[]): string {
  return xs[0]!;
}
