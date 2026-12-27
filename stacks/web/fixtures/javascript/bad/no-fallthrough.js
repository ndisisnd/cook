// expect: lint no-fallthrough
export function score(level) {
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
