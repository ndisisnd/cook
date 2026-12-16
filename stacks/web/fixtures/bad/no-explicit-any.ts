// expect: lint @typescript-eslint/no-explicit-any
export function size(value: any): number {
  return String(value).length;
}
