// expect: lint @typescript-eslint/no-unsafe-assignment
export function readConfig(text: string): unknown {
  const parsed = JSON.parse(text);
  return parsed;
}
