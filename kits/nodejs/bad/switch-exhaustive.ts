// expect: lint @typescript-eslint/switch-exhaustiveness-check
type Shape = 'circle' | 'square';

export function area(shape: Shape): number {
  switch (shape) {
    case 'circle':
      return 3;
  }
  return 0;
}
