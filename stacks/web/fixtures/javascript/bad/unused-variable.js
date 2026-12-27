// expect: lint @typescript-eslint/no-unused-vars
export function area(width, height) {
  const unused = width + height;
  return width * height;
}
