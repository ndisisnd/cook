import type { User } from './fetch-user.ts';

export interface UserRepo {
  find(id: string): Promise<User | null>;
  save(user: User): Promise<void>;
  remove(id: string): Promise<void>;
}

export async function renameUser(repo: Pick<UserRepo, 'find' | 'save'>, id: string, name: string): Promise<User> {
  const user = await repo.find(id);
  if (!user) {
    throw new RangeError(`User ${id} not found`);
  }
  const renamed = { ...user, name };
  await repo.save(renamed);
  return renamed;
}

export async function removeUser(repo: UserRepo, id: string): Promise<void> {
  await repo.remove(id);
}
