// expect: lint @typescript-eslint/no-implied-eval
export function tick(): void {
  setTimeout('tick()', 10);
}
