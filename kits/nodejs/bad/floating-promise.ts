// expect: lint @typescript-eslint/no-floating-promises
import { saveUser } from './db.ts';

export function handler(name: string): void {
  saveUser(name);
  void saveUser(name);
}
