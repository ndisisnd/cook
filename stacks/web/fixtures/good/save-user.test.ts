import { describe, expect, it, vi } from 'vitest';
import type { UserRepo } from './save-user.ts';
import { removeUser, renameUser } from './save-user.ts';

describe('renameUser', () => {
  it('saves the user with the new name', async () => {
    const repo = {
      find: vi.fn<UserRepo['find']>().mockResolvedValue({ id: '1', name: 'Ada' }),
      save: vi.fn<UserRepo['save']>().mockResolvedValue(undefined),
    } satisfies Pick<UserRepo, 'find' | 'save'>;

    await expect(renameUser(repo, '1', 'Grace')).resolves.toEqual({ id: '1', name: 'Grace' });
    expect(repo.save).toHaveBeenCalledExactlyOnceWith({ id: '1', name: 'Grace' });
  });
});

describe('removeUser', () => {
  it('removes by id', async () => {
    const remove = vi.fn<UserRepo['remove']>().mockResolvedValue(undefined);
    // A partial mock casts through unknown; production code may not.
    const repo = { remove } as unknown as UserRepo;

    await removeUser(repo, '7');

    expect(remove).toHaveBeenCalledExactlyOnceWith('7');
  });
});
