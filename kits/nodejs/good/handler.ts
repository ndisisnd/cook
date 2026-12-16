import { readFile } from 'node:fs/promises';
import { readFileSync } from 'node:fs';
import { fireAndForget, saveUser, type User } from './db.ts';

// Sync reads at module load are fine; the request path stays async.
const banner = readFileSync(new URL('../package.json', import.meta.url), 'utf8');

type Shape = 'circle' | 'square';

export function area(shape: Shape): number {
  switch (shape) {
    case 'circle':
      return 3;
    case 'square':
      return 4;
    default: {
      const unreachable: never = shape;
      throw new Error(`unknown shape ${String(unreachable)}`);
    }
  }
}

export async function handle(name: string): Promise<User | Error> {
  fireAndForget(saveUser(`${name}-audit`), (e) => { console.error(e); });
  try {
    const user = await saveUser(name);
    const motd = await readFile(new URL('../package.json', import.meta.url), 'utf8');
    console.log(banner.length + motd.length);
    return user;
  } catch (e: unknown) {
    return e instanceof Error ? e : new Error(String(e));
  }
}
