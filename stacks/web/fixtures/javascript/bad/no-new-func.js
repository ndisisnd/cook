// expect: lint no-new-func
export function compile(body) {
  return new Function(body);
}
