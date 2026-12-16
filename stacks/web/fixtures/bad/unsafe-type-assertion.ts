// expect: lint @typescript-eslint/no-unsafe-type-assertion
interface Settings {
  readonly theme: string;
}

export function readSettings(value: unknown): Settings {
  return value as Settings;
}
