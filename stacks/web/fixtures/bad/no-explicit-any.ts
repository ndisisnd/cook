// expect: lint @typescript-eslint/no-explicit-any
export function keys(value: any): string[] {
  return Object.keys(value as object);
}
