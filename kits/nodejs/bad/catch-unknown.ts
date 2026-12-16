// expect: typecheck TS18046 + lint @typescript-eslint/no-unsafe-return
export function parse(text: string): string {
  try {
    return String(JSON.parse(text));
  } catch (e) {
    return e.message;
  }
}
