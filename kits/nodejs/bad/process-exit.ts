// expect: lint n/no-process-exit
export function handler(ok: boolean): void {
  if (!ok) process.exit(1);
}
