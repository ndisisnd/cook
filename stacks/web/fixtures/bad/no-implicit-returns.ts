// expect: typecheck TS7030
export function sign(n: number): string | undefined {
  if (n > 0) {
    return 'positive';
  }
}
