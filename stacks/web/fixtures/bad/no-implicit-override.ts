// expect: typecheck TS4114
class Base {
  greet(): string {
    return 'hi';
  }
}

export class Child extends Base {
  greet(): string {
    return 'hello';
  }
}
