// expect: typecheck TS18046 + lint @typescript-eslint/no-unsafe-argument
export function report(run: () => void, log: (text: string) => void): void {
  try {
    run();
  } catch (error) {
    log(error.message);
  }
}
