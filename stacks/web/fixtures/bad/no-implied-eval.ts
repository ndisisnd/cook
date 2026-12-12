// expect: lint @typescript-eslint/no-implied-eval
export function later(code: string): void {
  setTimeout(code, 10);
}
