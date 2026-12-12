// expect: lint @typescript-eslint/switch-exhaustiveness-check
type Shape = { kind: 'circle'; r: number } | { kind: 'square'; side: number };

export function area(shape: Shape): number {
  switch (shape.kind) {
    case 'circle':
      return Math.PI * shape.r * shape.r;
    default:
      return 0;
  }
}
