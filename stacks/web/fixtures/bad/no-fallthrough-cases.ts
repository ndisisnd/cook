// expect: typecheck TS7029
export function score(level: number): number {
  let total = 0;
  switch (level) {
    case 1:
      total += 1;
    case 2:
      total += 2;
      break;
  }
  return total;
}
