// expect: typecheck TS6133
export function area(width: number, height: number): number {
  const unused = width + height;
  return width * height;
}
