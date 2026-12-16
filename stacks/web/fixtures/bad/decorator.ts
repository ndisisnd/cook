// expect: lint no-restricted-syntax
function logged<This, Args extends unknown[], Return>(
  target: (this: This, ...args: Args) => Return,
  _context: ClassMethodDecoratorContext<This, (this: This, ...args: Args) => Return>,
): (this: This, ...args: Args) => Return {
  return target;
}

export class Greeter {
  @logged
  greet(name: string): string {
    return `Hello, ${name}`;
  }
}
