// expect: lint n/prefer-node-protocol
import { readFile } from 'fs/promises';

export function load(): Promise<string> {
  return readFile('motd.txt', 'utf8');
}
