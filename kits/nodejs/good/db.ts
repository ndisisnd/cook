import { setTimeout as sleep } from 'node:timers/promises';

export interface User {
  name: string;
}

export async function saveUser(name: string): Promise<User> {
  await sleep(1);
  return { name };
}

// Fire-and-forget goes through one helper that owns the rejection.
export function fireAndForget(p: Promise<unknown>, log: (e: unknown) => void): void {
  p.catch(log);
}
