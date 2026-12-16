// expect: lint @typescript-eslint/no-implied-eval
export const make = (body: string): unknown => new Function(body);
