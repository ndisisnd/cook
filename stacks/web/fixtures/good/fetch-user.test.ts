import { afterEach, describe, expect, it, vi } from 'vitest';
import { UserNotFoundError, fetchUser } from './fetch-user.ts';

afterEach(() => {
  vi.unstubAllGlobals();
});

describe('fetchUser', () => {
  it('rejects when the user does not exist', async () => {
    vi.stubGlobal('fetch', vi.fn<typeof fetch>().mockResolvedValue(new Response(null, { status: 404 })));

    await expect(fetchUser('42')).rejects.toThrow(UserNotFoundError);
  });

  it('returns the parsed user', async () => {
    const user = { id: '42', name: 'Ada' };
    vi.stubGlobal('fetch', vi.fn<typeof fetch>().mockResolvedValue(Response.json(user)));

    await expect(fetchUser('42')).resolves.toEqual(user);
  });
});
