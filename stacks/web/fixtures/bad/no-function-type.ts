// expect: lint @typescript-eslint/no-unsafe-function-type
export function run(callback: Function): void {
  callback.call(null);
}
