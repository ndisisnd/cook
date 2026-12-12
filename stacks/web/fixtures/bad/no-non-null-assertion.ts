// expect: lint @typescript-eslint/no-non-null-assertion
export function firstChar(text: string | null): string {
  return text!.charAt(0);
}
