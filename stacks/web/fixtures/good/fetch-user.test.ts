import { http, HttpResponse } from 'msw';
import { setupServer } from 'msw/node';
import { afterAll, afterEach, beforeAll, describe, expect, it } from 'vitest';
import { UserNotFoundError, fetchUser } from './fetch-user.ts';

const server = setupServer();

beforeAll(() => {
  server.listen({ onUnhandledFrame: 'error' });
});
afterEach(() => {
  server.resetHandlers();
});
afterAll(() => {
  server.close();
});

describe('fetchUser', () => {
  it('rejects when the user does not exist', async () => {
    server.use(http.get('/api/users/:id', () => new HttpResponse(null, { status: 404 })));

    await expect(fetchUser('42')).rejects.toThrow(UserNotFoundError);
  });

  it('returns the parsed user', async () => {
    const user = { id: '42', name: 'Ada' };
    server.use(http.get('/api/users/:id', () => HttpResponse.json(user)));

    await expect(fetchUser('42')).resolves.toEqual(user);
  });
});
