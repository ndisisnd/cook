// expect: lint n/no-sync
import { readFileSync } from 'node:fs';

export function handler(): string {
  return readFileSync('motd.txt', 'utf8');
}
